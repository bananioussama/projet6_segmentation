"""
dbscan_distribue.py — DBSCAN distribué sur Spark par partitionnement en grille (Étape 8).

Principe (inspiré de MR-DBSCAN, He et al., 2011) :

  1. PARTITIONNEMENT EN GRILLE
     L'espace (2 ou 3 composantes PCA) est découpé en cellules hypercubiques de
     côté `taille_cellule` (>= 2·eps). Chaque point a une cellule « maison ».

  2. MARGE DE CHEVAUCHEMENT (halo) DE LARGEUR eps
     Un point situé à moins de eps du bord de sa cellule est AUSSI copié dans la
     ou les cellules voisines concernées. Chaque cellule étendue contient donc :
     ses points maison + tous les points situés à moins de eps de la cellule.
     => pour un point maison, son eps-voisinage est ENTIÈREMENT présent dans sa
        cellule étendue : son statut de point cœur calculé localement est EXACT.

  3. DBSCAN LOCAL EN PARALLÈLE
     groupBy(cellule).applyInPandas(...) exécute sklearn.cluster.DBSCAN sur
     chaque cellule étendue, dans les workers Python de Spark.
     Propriété clé : sur un sous-ensemble, on ne peut que SOUS-estimer le nombre
     de voisins. Un point cœur local est donc toujours un point cœur global,
     et chaque cluster local est inclus dans un cluster global.

  4. FUSION PAR UNION-FIND
     Un point copié dans plusieurs cellules peut appartenir à plusieurs clusters
     locaux. Si ce point est un point cœur GLOBAL (statut lu dans sa cellule
     maison), tous les clusters locaux qui le contiennent appartiennent au même
     cluster global : on les fusionne (Union-Find). Un point frontière partagé
     ne provoque PAS de fusion (comme dans DBSCAN, il est rattaché à l'un des
     clusters, de façon arbitraire).

Résultat : la partition obtenue est celle du DBSCAN exact, à l'affectation près
des points frontière ambigus (atteignables depuis deux clusters), qui est déjà
arbitraire dans l'algorithme séquentiel (elle dépend de l'ordre de parcours).

Dépendances : pyspark >= 3.0 (applyInPandas), pyarrow, pandas, numpy et
scikit-learn installés sur CHAQUE worker. Le module est envoyé aux workers par
SparkContext.addPyFile.
"""

import itertools
import time
from pathlib import Path

import numpy as np
import pandas as pd
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T


# --------------------------------------------------------------------------
# Étape 2 : affectation des points aux cellules (maison + halo)
# --------------------------------------------------------------------------
def _cellules_du_point(coords, origine, taille, eps):
    """Liste des cellules (tuples d'indices) qui doivent contenir ce point.

    Dans chaque dimension, le point appartient à sa cellule c ; il est aussi
    copié en c-1 (resp. c+1) s'il est à moins de eps du bord inférieur
    (resp. supérieur). Le produit cartésien couvre aussi les cellules
    diagonales. Comme taille >= 2·eps, seules les cellules adjacentes sont
    concernées.
    """
    choix = []
    for x, o in zip(coords, origine):
        c = int(np.floor((x - o) / taille))
        bas, haut = o + c * taille, o + (c + 1) * taille
        options = [c]
        if x - bas < eps:
            options.append(c - 1)
        if haut - x <= eps:
            options.append(c + 1)
        choix.append(options)
    return list(itertools.product(*choix))


def _cle(cellule):
    return "_".join(str(i) for i in cellule)


# --------------------------------------------------------------------------
# Étape 4 : Union-Find (structure de partition, avec compression de chemin)
# --------------------------------------------------------------------------
class UnionFind:
    def __init__(self):
        self.parent = {}

    def trouver(self, x):
        self.parent.setdefault(x, x)
        racine = x
        while self.parent[racine] != racine:
            racine = self.parent[racine]
        while self.parent[x] != racine:            # compression de chemin
            self.parent[x], x = racine, self.parent[x]
        return racine

    def unir(self, a, b):
        ra, rb = self.trouver(a), self.trouver(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


# --------------------------------------------------------------------------
# Fonction principale
# --------------------------------------------------------------------------
def dbscan_distribue(spark: SparkSession, df: DataFrame, col_id: str, colonnes: list,
                     eps: float, min_samples: int, taille_cellule: float = None):
    """DBSCAN distribué. Renvoie (DataFrame Spark [col_id, label, coeur], statistiques).

    label = -1 pour le bruit, 0..K-1 pour les clusters globaux.
    taille_cellule : côté des cellules de la grille ; >= 2·eps (par défaut 4·eps).
    """
    if taille_cellule is None:
        taille_cellule = 4 * eps
    if taille_cellule < 2 * eps:
        raise ValueError("taille_cellule doit être >= 2·eps (le halo ne doit toucher que les cellules adjacentes)")

    # Le module doit être importable dans les workers Python de Spark
    spark.sparkContext.addPyFile(str(Path(__file__).resolve()))
    t0 = time.perf_counter()
    stats = {"eps": eps, "min_samples": min_samples, "taille_cellule": taille_cellule, "dimension": len(colonnes)}

    # Origine de la grille = coin inférieur de la boîte englobante (une seule passe)
    origine = [float(v) for v in df.agg(*[F.min(c) for c in colonnes]).first()]

    # --- Étape 2 : chaque point est émis vers sa cellule maison et ses cellules de halo
    schema_cell = T.ArrayType(T.StructType([T.StructField("cellule", T.StringType()),
                                            T.StructField("maison", T.BooleanType())]))

    @F.udf(schema_cell)
    def affecter(*coords):
        cellules = _cellules_du_point(coords, origine, taille_cellule, eps)
        maison = tuple(int(np.floor((x - o) / taille_cellule)) for x, o in zip(coords, origine))
        return [(_cle(c), c == maison) for c in cellules]

    copies = (df.select(F.col(col_id).cast("string").alias("id"), *colonnes)
                .withColumn("c", F.explode(affecter(*colonnes)))
                .select("id", *colonnes, F.col("c.cellule").alias("cellule"), F.col("c.maison").alias("maison")))

    # --- Étape 3 : DBSCAN local dans chaque cellule étendue (workers Python)
    def dbscan_local(pdf: pd.DataFrame) -> pd.DataFrame:
        from sklearn.cluster import DBSCAN
        modele = DBSCAN(eps=eps, min_samples=min_samples).fit(pdf[colonnes].to_numpy())
        coeur = np.zeros(len(pdf), dtype=bool)
        coeur[modele.core_sample_indices_] = True
        return pd.DataFrame({"id": pdf["id"].values, "cellule": pdf["cellule"].values,
                             "maison": pdf["maison"].values, "label_local": modele.labels_.astype("int64"),
                             "coeur_local": coeur, "nb_points_cellule": len(pdf)})

    schema_local = ("id string, cellule string, maison boolean, label_local long, "
                    "coeur_local boolean, nb_points_cellule long")
    locaux = copies.groupBy("cellule").applyInPandas(dbscan_local, schema=schema_local).cache()

    # Statistiques de répartition (équilibre de charge)
    par_cellule = locaux.groupBy("cellule").agg(F.count("*").alias("n"),
                                                F.sum(F.col("maison").cast("int")).alias("n_maison")).toPandas()
    n_points = int(par_cellule.n_maison.sum())
    stats.update({
        "nb_cellules": len(par_cellule),
        "points_par_cellule_max": int(par_cellule.n.max()),
        "points_par_cellule_median": float(par_cellule.n.median()),
        "facteur_replication": float(par_cellule.n.sum() / n_points),
        "desequilibre_max_sur_moyenne": float(par_cellule.n.max() / par_cellule.n.mean()),
    })

    # --- Étape 4 : statut cœur GLOBAL = statut dans la cellule maison (exact)
    coeur_global = locaux.filter("maison").select("id", F.col("coeur_local").alias("coeur"))
    dans_cluster = (locaux.filter(F.col("label_local") >= 0)
                          .withColumn("cluster_local", F.concat_ws(":", "cellule", F.col("label_local").cast("string")))
                          .join(coeur_global, "id"))

    # Arêtes de fusion : clusters locaux partageant un point cœur global
    aretes = (dans_cluster.filter("coeur")
                          .groupBy("id").agg(F.collect_set("cluster_local").alias("cl"))
                          .filter(F.size("cl") > 1).select("cl").toPandas())
    tous_clusters = [r[0] for r in dans_cluster.select("cluster_local").distinct().collect()]

    uf = UnionFind()
    for cl in tous_clusters:
        uf.trouver(cl)
    for cl in aretes.cl:
        cl = sorted(cl)
        for autre in cl[1:]:
            uf.unir(cl[0], autre)
    racines = sorted({uf.trouver(cl) for cl in tous_clusters})
    numero = {r: i for i, r in enumerate(racines)}
    correspondance = pd.DataFrame({"cluster_local": tous_clusters,
                                   "label": [numero[uf.trouver(cl)] for cl in tous_clusters]})
    stats.update({"nb_clusters_locaux": len(tous_clusters), "nb_fusions": len(aretes),
                  "nb_clusters": len(racines)})

    # Label final d'un point : celui de sa copie maison si elle est dans un cluster,
    # sinon celui d'une de ses copies de halo (point frontière vu depuis une cellule voisine),
    # sinon bruit (-1).
    corr_spark = F.broadcast(spark.createDataFrame(correspondance))
    etiquettes = (dans_cluster.join(corr_spark, "cluster_local")
                              .groupBy("id")
                              .agg(F.min(F.when(F.col("maison"), F.col("label"))).alias("label_maison"),
                                   F.min("label").alias("label_halo")))
    resultat = (coeur_global.join(etiquettes, "id", "left")
                            .select(F.col("id").alias(col_id),
                                    F.coalesce("label_maison", "label_halo", F.lit(-1)).cast("int").alias("label"),
                                    "coeur"))
    resultat = resultat.cache()
    stats["nb_points"] = resultat.count()
    stats["part_bruit_pct"] = 100 * resultat.filter("label = -1").count() / stats["nb_points"]
    stats["duree_s"] = time.perf_counter() - t0
    locaux.unpersist()
    return resultat, stats

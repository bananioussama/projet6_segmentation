"""
features.py — Construction et transformation des variables client (Étape 4).

  * construire_features() : agrège les transactions propres en 1 ligne par
    client (groupBy("Customer ID")), entièrement en Spark ;
  * transformer_features() : log1p des variables à forte asymétrie,
    winsorisation du taux d'annulation ;
  * pipeline_normalisation() : VectorAssembler + StandardScaler (Spark ML).

Les mêmes fonctions servent à l'étape 10 (passage à l'échelle).
"""

from pyspark.ml import Pipeline
from pyspark.ml.feature import StandardScaler, VectorAssembler
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

CID = "Customer ID"

# Variables candidates (avant sélection) — ordre de présentation du rapport
CANDIDATES = ["Recency", "Frequency", "Monetary", "PanierMoyen", "NbProduits",
              "QuantiteTotale", "Anciennete", "DelaiMoyenAchats", "TauxAnnulation", "NbPays"]

# Choix justifiés dans le notebook 03 (asymétrie, corrélations, sens métier)
VARIABLES_LOG = ["Frequency", "Monetary", "PanierMoyen", "NbProduits", "DelaiMoyenAchats"]
VARIABLES_BRUTES = ["Recency", "Anciennete"]
VARIABLE_WINSOR = "TauxAnnulation"

# Les 8 variables du modèle, dans l'espace transformé
VARIABLES_MODELE = ["Recency", "log_Frequency", "log_Monetary", "log_PanierMoyen",
                    "log_NbProduits", "Anciennete", "log_DelaiMoyenAchats", "TauxAnnulation_w"]
# Libellés lisibles pour les figures
LIBELLES = {
    "Recency": "Récence (j)", "Frequency": "Fréquence (factures)", "Monetary": "Monetary (£)",
    "PanierMoyen": "Panier moyen (£)", "NbProduits": "Nb produits distincts",
    "QuantiteTotale": "Quantité totale", "Anciennete": "Ancienneté (j)",
    "DelaiMoyenAchats": "Délai moyen entre achats (j)", "TauxAnnulation": "Taux d'annulation",
    "NbPays": "Nb de pays",
    "log_Frequency": "log(1+Fréquence)", "log_Monetary": "log(1+Monetary)",
    "log_PanierMoyen": "log(1+Panier moyen)", "log_NbProduits": "log(1+Nb produits)",
    "log_DelaiMoyenAchats": "log(1+Délai entre achats)", "TauxAnnulation_w": "Taux d'annulation (winsorisé)",
}


def date_reference(transactions: DataFrame):
    """Date de référence = jour de la dernière transaction observée + 1 jour."""
    return transactions.agg(F.date_add(F.to_date(F.max("InvoiceDate")), 1)).first()[0]


def construire_features(transactions: DataFrame, date_ref) -> DataFrame:
    """Une ligne par client à partir de la table transactions_propres.

    - ventes nettes       = lignes de vente non appariées (achats réellement conservés)
    - annulations résid.  = annulations non appariées (retours partiels...) -> déduites
    - toutes annulations  = base du taux d'annulation
    """
    ref = F.lit(date_ref).cast("date")
    jour = F.to_date("InvoiceDate")
    est_vente = F.col("TypeLigne") == "vente"
    est_annul = F.col("TypeLigne") == "annulation"

    ventes = transactions.filter(est_vente & ~F.col("Apparie"))
    residuelles = transactions.filter(est_annul & ~F.col("Apparie"))

    agg_ventes = ventes.groupBy(CID).agg(
        F.max(jour).alias("DernierAchat"),
        F.min(jour).alias("PremierAchat"),
        F.countDistinct("Invoice").alias("Frequency"),
        F.countDistinct(jour).alias("NbJoursAchat"),
        F.sum("Montant").alias("MontantVentes"),
        F.sum("Quantity").alias("QuantiteVentes"),
        F.countDistinct("StockCode").alias("NbProduits"),
        F.countDistinct("Country").alias("NbPays"),
    )
    agg_resid = residuelles.groupBy(CID).agg(
        F.sum("Montant").alias("AnnulationsResiduelles"),
        F.sum("Quantity").alias("QuantiteAnnulee"),
    )
    agg_taux = transactions.groupBy(CID).agg(
        F.sum(F.when(est_vente, F.col("Montant"))).alias("AchatsBruts"),
        (-F.sum(F.when(est_annul, F.col("Montant")))).alias("MontantAnnuleTotal"),
    )
    # Pays principal : pays qui concentre le plus de CA du client
    rang = Window.partitionBy(CID).orderBy(F.desc("ca"), "Country")
    pays = (ventes.groupBy(CID, "Country").agg(F.sum("Montant").alias("ca"))
                  .withColumn("r", F.row_number().over(rang)).filter("r = 1")
                  .select(CID, F.col("Country").alias("PaysPrincipal")))

    f = (agg_ventes.join(agg_resid, CID, "left").join(agg_taux, CID, "left").join(pays, CID, "left")
                   .fillna(0, subset=["AnnulationsResiduelles", "QuantiteAnnulee", "MontantAnnuleTotal"]))

    return (f
        .withColumn("Recency", F.datediff(ref, "DernierAchat"))
        .withColumn("Anciennete", F.datediff(ref, "PremierAchat"))
        .withColumn("Monetary", F.round(F.col("MontantVentes") + F.col("AnnulationsResiduelles"), 2))
        .withColumn("PanierMoyen", F.round(F.col("Monetary") / F.col("Frequency"), 2))
        .withColumn("QuantiteTotale", F.greatest(F.col("QuantiteVentes") + F.col("QuantiteAnnulee"), F.lit(0)))
        # Délai moyen entre deux jours d'achat ; si un seul jour d'achat, il est inconnu :
        # on l'impute par l'ancienneté (borne inférieure : aucun réachat depuis le 1er achat).
        .withColumn("DelaiImpute", F.col("NbJoursAchat") == 1)
        .withColumn("DelaiMoyenAchats", F.round(F.when(
            F.col("NbJoursAchat") > 1,
            F.datediff("DernierAchat", "PremierAchat") / (F.col("NbJoursAchat") - 1)
        ).otherwise(F.col("Anciennete").cast("double")), 2))
        .withColumn("TauxAnnulation", F.round(F.least(
            F.col("MontantAnnuleTotal") / F.col("AchatsBruts"), F.lit(1.0)), 4))
        .withColumn("HorsRU", (F.col("PaysPrincipal") != "United Kingdom").cast("int"))
    )


def transformer_features(f: DataFrame, seuil_taux: float) -> DataFrame:
    """log1p des variables asymétriques + winsorisation du taux d'annulation."""
    for c in VARIABLES_LOG:
        f = f.withColumn(f"log_{c}", F.log1p(F.col(c)))
    return f.withColumn("TauxAnnulation_w", F.least(F.col(VARIABLE_WINSOR), F.lit(seuil_taux)))


def pipeline_normalisation(colonnes=VARIABLES_MODELE) -> Pipeline:
    """VectorAssembler (colonnes -> vecteur) puis StandardScaler centré-réduit."""
    return Pipeline(stages=[
        VectorAssembler(inputCols=list(colonnes), outputCol="features_brutes"),
        StandardScaler(inputCol="features_brutes", outputCol="features", withMean=True, withStd=True),
    ])

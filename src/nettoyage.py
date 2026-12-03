"""
nettoyage.py — Règles de nettoyage des transactions (Étape 3).

Contient :
  * la liste explicite des codes qui ne sont pas des produits (services,
    frais, écritures comptables, tests) ;
  * apparier_annulations() : repère les ventes intégralement annulées.

Tout est écrit avec l'API DataFrame de Spark : aucune donnée n'est rapatriée
sur le driver, le traitement passe donc à l'échelle comme le reste du pipeline.
"""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

# Codes observés à l'étape 2 (tableau eda_11) qui ne correspondent pas à
# l'achat d'un produit. Les codes atypiques qui SONT des produits (DCGS..., PADS,
# SP1002) ne figurent pas dans cette liste et sont conservés.
CODES_NON_PRODUITS = {
    "POST": "frais de port",
    "DOT": "frais de port (site dotcom)",
    "C2": "transport (carriage)",
    "C3": "transport (carriage)",
    "M": "saisie manuelle",
    "m": "saisie manuelle",
    "D": "remise (discount)",
    "S": "échantillons (samples)",
    "B": "ajustement de créance douteuse",
    "BANK CHARGES": "frais bancaires",
    "ADJUST": "ajustement comptable",
    "ADJUST2": "ajustement comptable",
    "AMAZONFEE": "commission Amazon",
    "CRUK": "commission caritative (Cancer Research UK)",
    "TEST001": "produit de test",
    "TEST002": "produit de test",
    "GIFT": "bon d'achat",
}
PREFIXE_BONS_ACHAT = "gift_"          # gift_0001_10 ... gift_0001_90 : bons d'achat


def est_code_non_produit():
    """Condition Spark : vraie si StockCode est un service / une écriture."""
    return (F.col("StockCode").isin(list(CODES_NON_PRODUITS))
            | F.col("StockCode").startswith(PREFIXE_BONS_ACHAT))


def apparier_annulations(df: DataFrame) -> DataFrame:
    """Marque (colonne booléenne `Apparie`) les couples vente / annulation qui se
    compensent EXACTEMENT : même client, même produit, même prix unitaire,
    quantité opposée, la vente étant antérieure ou simultanée à l'annulation.

    Principe (appariement un-pour-un, sans boucle) :
      1. on numérote, dans chaque groupe (client, produit, prix, |quantité|),
         les ventes d'une part et les annulations d'autre part, par ordre
         chronologique (row_number sur une fenêtre) ;
      2. la k-ième annulation est associée à la k-ième vente du même groupe ;
      3. le couple n'est retenu que si la vente précède l'annulation.
    Une annulation partielle (ex. 5 unités retournées sur 10) n'est pas
    appariée : elle sera déduite au niveau client lors de l'agrégation.

    Prérequis : colonnes TypeLigne ('vente' / 'annulation'), Quantity, Price,
    StockCode, InvoiceDate, Invoice, `Customer ID` ; lignes déjà dédoublonnées.
    """
    cle = ["Customer ID", "StockCode", "Price", "_q"]
    base = (df.withColumn("_id", F.monotonically_increasing_id())
              .withColumn("_q", F.abs("Quantity"))
              .withColumn("_rang", F.row_number().over(
                  Window.partitionBy(*cle, "TypeLigne").orderBy("InvoiceDate", "Invoice", "_id")))
              .cache())   # le cache fige les identifiants _id pour les deux branches

    ventes = base.filter(F.col("TypeLigne") == "vente").select(
        *cle, "_rang", F.col("_id").alias("_id_vente"), F.col("InvoiceDate").alias("_date_vente"))
    annulations = base.filter(F.col("TypeLigne") == "annulation").select(
        *cle, "_rang", F.col("_id").alias("_id_annul"), F.col("InvoiceDate").alias("_date_annul"))

    paires = (annulations.join(ventes, on=cle + ["_rang"], how="inner")
                         .filter(F.col("_date_vente") <= F.col("_date_annul")))
    ids_apparies = (paires.select(F.explode(F.array("_id_vente", "_id_annul")).alias("_id"))
                          .withColumn("Apparie", F.lit(True)))

    return (base.join(ids_apparies, on="_id", how="left")
                .fillna(False, subset=["Apparie"])
                .drop("_id", "_q", "_rang"))

"""
conversion_donnees.py — Conversion du fichier Excel UCI en CSV puis en Parquet.

Pourquoi ce script ?
  * Spark ne lit pas le format .xlsx nativement (il faudrait la bibliothèque
    externe spark-excel, une dépendance JVM de plus). Le fichier ne fait que
    ~45 Mo : pandas + openpyxl le lisent en quelques minutes, une seule fois.
  * Le classeur contient DEUX feuilles ("Year 2009-2010" et "Year 2010-2011")
    qu'il faut fusionner. On garde la feuille d'origine dans une colonne
    `Feuille` pour pouvoir contrôler un éventuel chevauchement de dates.
  * Le CSV sert d'échange universel ; le Parquet (colonnaire, typé, compressé)
    est le format de travail de Spark pour toutes les étapes suivantes.

Exécution : python src/conversion_donnees.py   (idempotent : ne refait rien si
les fichiers existent déjà, sauf avec l'option --force)
"""

import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config_spark import DATA_RAW

FICHIER_EXCEL = DATA_RAW / "online_retail_II.xlsx"
FICHIER_CSV = DATA_RAW / "online_retail_II.csv"
FICHIER_PARQUET = DATA_RAW / "online_retail_II.parquet"
URL_UCI = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

# Schéma Spark explicite : évite l'inférence (lente et parfois fausse, par ex.
# Invoice lu comme entier alors que certaines factures commencent par "C").
SCHEMA_DDL = (
    "Invoice STRING, StockCode STRING, Description STRING, Quantity INT, "
    "InvoiceDate TIMESTAMP, Price DOUBLE, `Customer ID` STRING, Country STRING, "
    "Feuille STRING"
)


def excel_vers_csv(force: bool = False) -> Path:
    """Lit les deux feuilles Excel, les empile et écrit un CSV unique."""
    if FICHIER_CSV.exists() and not force:
        print(f"CSV déjà présent : {FICHIER_CSV.name}")
        return FICHIER_CSV
    if not FICHIER_EXCEL.exists():
        raise FileNotFoundError(
            f"{FICHIER_EXCEL} introuvable. Télécharger {URL_UCI} et l'extraire dans data/raw/.")

    t0 = time.time()
    # sheet_name=None -> dictionnaire {nom_feuille: DataFrame}
    # Invoice et StockCode en texte : ils mélangent chiffres et lettres (C489449, 85123A).
    feuilles = pd.read_excel(FICHIER_EXCEL, sheet_name=None, engine="openpyxl",
                             dtype={"Invoice": str, "StockCode": str})
    morceaux = []
    for nom, df in feuilles.items():
        print(f"  feuille '{nom}' : {len(df):,} lignes, colonnes = {list(df.columns)}")
        morceaux.append(df.assign(Feuille=nom))
    df = pd.concat(morceaux, ignore_index=True)

    # Customer ID est lu en flottant (13085.0) à cause des valeurs manquantes :
    # on le convertit en entier nullable puis en texte ("13085"), c'est un identifiant.
    df["Customer ID"] = df["Customer ID"].astype("Int64").astype("string")

    df.to_csv(FICHIER_CSV, index=False, date_format="%Y-%m-%d %H:%M:%S")
    print(f"CSV écrit : {FICHIER_CSV.name} — {len(df):,} lignes en {time.time() - t0:.0f} s")
    return FICHIER_CSV


def csv_vers_parquet(spark, force: bool = False) -> Path:
    """Relit le CSV avec Spark (schéma explicite) et l'enregistre en Parquet."""
    if FICHIER_PARQUET.exists() and not force:
        print(f"Parquet déjà présent : {FICHIER_PARQUET.name}")
        return FICHIER_PARQUET
    df = (spark.read
          .option("header", True)
          .option("escape", '"')          # pandas double les guillemets internes
          .option("timestampFormat", "yyyy-MM-dd HH:mm:ss")
          .schema(SCHEMA_DDL)
          .csv(str(FICHIER_CSV)))
    df.write.mode("overwrite").parquet(str(FICHIER_PARQUET))
    print(f"Parquet écrit : {FICHIER_PARQUET.name}")
    return FICHIER_PARQUET


def fusionner_feuilles(df):
    """Supprime le chevauchement temporel entre les deux feuilles Excel.

    Constat (vérifié à l'étape 2) : la feuille "Year 2009-2010" se termine le
    09/12/2010 alors que "Year 2010-2011" commence le 01/12/2010. Les lignes de
    cette période figurent dans les DEUX feuilles, à l'identique. On conserve
    la feuille la plus récente pour cette période et on retire les lignes de
    la feuille 2009-2010 postérieures au début de la feuille 2010-2011.
    """
    from pyspark.sql import functions as F
    debut_2010_2011 = (df.filter(F.col("Feuille") == "Year 2010-2011")
                         .agg(F.min("InvoiceDate")).first()[0])
    chevauchement = ((F.col("Feuille") == "Year 2009-2010")
                     & (F.col("InvoiceDate") >= F.lit(debut_2010_2011)))
    return df.filter(~chevauchement)


def charger_transactions(spark, fusion: bool = True):
    """Charge les transactions brutes (Parquet) ; fusion=True retire le chevauchement."""
    df = spark.read.parquet(str(FICHIER_PARQUET))
    return fusionner_feuilles(df) if fusion else df


if __name__ == "__main__":
    force = "--force" in sys.argv
    excel_vers_csv(force=force)
    from config_spark import creer_spark
    spark = creer_spark("Conversion_Excel_Parquet")
    csv_vers_parquet(spark, force=force)
    print("Lignes dans le Parquet :", spark.read.parquet(str(FICHIER_PARQUET)).count())
    spark.stop()

"""
config_spark.py — Configuration centralisée de l'environnement et de la SparkSession.

Tous les notebooks du projet importent ce module pour :
  * fixer les variables d'environnement (JAVA_HOME, HADOOP_HOME, PYSPARK_PYTHON)
    sans toucher à la configuration globale de Windows ;
  * créer une SparkSession identique partout (mêmes paramètres = résultats comparables) ;
  * exposer les chemins du projet et la graine aléatoire SEED = 42.
"""

import os
import sys
import random
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# 1. Chemins du projet (calculés à partir de l'emplacement de ce fichier)
# ---------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]          # .../projet6_segmentation
DATA_RAW = RACINE / "data" / "raw"
DATA_PROCESSED = RACINE / "data" / "processed"
FIGURES = RACINE / "figures"
OUTPUTS = RACINE / "outputs"

# ---------------------------------------------------------------------------
# 2. Reproductibilité : une seule graine pour tout le projet
# ---------------------------------------------------------------------------
SEED = 42
random.seed(SEED)
np.random.seed(SEED)

# ---------------------------------------------------------------------------
# 3. Variables d'environnement (spécifiques au processus Python courant)
# ---------------------------------------------------------------------------
# Java 17 : PySpark 3.5 ne fonctionne qu'avec Java 8, 11 ou 17.
# On pointe explicitement vers Java 17 pour ne pas dépendre du Java par défaut
# de la machine (ici Java 25, incompatible).
SOUS_WINDOWS = os.name == "nt"
if SOUS_WINDOWS:
    JAVA17_PAR_DEFAUT = r"C:\Program Files\Eclipse Adoptium\jdk-17.0.21.10002-hotspot"
else:  # Linux / Google Colab (paquet openjdk-17-jdk-headless)
    JAVA17_PAR_DEFAUT = "/usr/lib/jvm/java-17-openjdk-amd64"
os.environ["JAVA_HOME"] = os.environ.get("JAVA17_HOME", JAVA17_PAR_DEFAUT)

chemins_prioritaires = [str(Path(os.environ["JAVA_HOME"]) / "bin")]
if SOUS_WINDOWS:
    # HADOOP_HOME : sous Windows, Spark a besoin de winutils.exe et hadoop.dll
    # pour écrire sur le disque local (CSV, Parquet). Ils sont livrés dans le projet.
    os.environ["HADOOP_HOME"] = str(RACINE / "hadoop")
    chemins_prioritaires.append(str(RACINE / "hadoop" / "bin"))

# Le PATH doit contenir java.exe (Java 17) et hadoop.dll en priorité.
os.environ["PATH"] = os.pathsep.join(chemins_prioritaires + [os.environ.get("PATH", "")])

# Le driver et les workers Python doivent utiliser le MÊME interpréteur
# (celui du venv), sinon erreurs de version entre driver et executors.
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable


def creer_spark(nom_app: str = "Projet6_Segmentation_Clients",
                memoire_driver: str = "8g",
                nb_coeurs: int | None = None):
    """Crée (ou récupère) la SparkSession du projet.

    Paramètres
    ----------
    nom_app : nom affiché dans la Spark UI.
    memoire_driver : en mode local, le driver EST l'exécuteur : toute la
        mémoire de calcul passe par ce paramètre.
    nb_coeurs : nombre de threads locaux ; None = tous les cœurs (local[*]).
    """
    from pyspark.sql import SparkSession

    coeurs = nb_coeurs or os.cpu_count() or 4
    master = f"local[{nb_coeurs}]" if nb_coeurs else "local[*]"

    spark = (
        SparkSession.builder
        .appName(nom_app)
        .master(master)
        .config("spark.driver.memory", memoire_driver)
        # Par défaut Spark crée 200 partitions après chaque shuffle (groupBy, join).
        # En local, 200 micro-tâches coûtent plus en ordonnancement qu'elles ne
        # rapportent : on vise ~2 partitions par cœur.
        .config("spark.sql.shuffle.partitions", str(2 * coeurs))
        # Arrow accélère les échanges Spark <-> pandas (toPandas, applyInPandas).
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        # Dates : comportement stable pour le parsing des InvoiceDate.
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.legacy.timeParserPolicy", "LEGACY")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")   # masque les logs verbeux
    return spark


def sauver_table(tableau, nom_fichier: str):
    """Enregistre un DataFrame pandas dans outputs/ (CSV UTF-8 avec BOM : accents
    correctement affichés à l'ouverture dans Excel)."""
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    chemin = OUTPUTS / nom_fichier
    tableau.to_csv(chemin, index=False, encoding="utf-8-sig")
    print(f"Tableau sauvegardé : {chemin.relative_to(RACINE)}")


def sauver_figure(fig, nom_fichier: str, dpi: int = 150):
    """Enregistre une figure matplotlib dans figures/ (150 dpi, marges ajustées)."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    chemin = FIGURES / nom_fichier
    fig.savefig(chemin, dpi=dpi, bbox_inches="tight")
    print(f"Figure sauvegardée : {chemin.relative_to(RACINE)}")
    return chemin

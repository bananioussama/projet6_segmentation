# Projet 6 — Segmentation des clients par Machine Learning non supervisé

Module : Big Data — EMSI — 2026-2027
Réalisé par : BANANI Oussama, ESSIFI Aymene, LANOUARI Mouna, ZIDANI Rihab
Données : *Online Retail II* (UCI Machine Learning Repository)
Outils : Apache Spark 3.5 (PySpark, MLlib), scikit-learn, pandas

## Arborescence

```
projet6_segmentation/
  data/raw/            données brutes (Excel UCI, CSV / Parquet fusionnés)
  data/processed/      données nettoyées et table de features clients
  notebooks/           00 à 08, à exécuter dans l'ordre (voir le tableau ci-dessous)
  src/                 config_spark.py (session Spark, sauvegardes), conversion_donnees.py
                       (Excel -> CSV -> Parquet, fusion des feuilles), nettoyage.py,
                       features.py, dbscan_distribue.py, style_graphiques.py, schemas.py
  figures/             figures PNG numérotées fig00 à fig36 (150 dpi)
  outputs/             tableaux de résultats (CSV)
  docs/                cas_metier.md, dictionnaire_variables.md, checklist_criteres.md
  rapport/             rapport_TP.docx (+ generer_rapport.py)
  presentation/        presentation.pptx : version orale simple et interactive, 17 diapositives (generer_presentation.py)
                       presentation_technique.pptx : version détaillée, 18 diapositives (generer_presentation_technique.py)
  hadoop/bin/          winutils.exe + hadoop.dll (Windows uniquement)
  requirements.txt     versions figées des dépendances
```

## Installation sous Windows

### 1. Pourquoi des versions précises ?
PySpark 3.5.x fonctionne **uniquement** avec Java 8, 11 ou 17, et Python 3.8 à 3.11.
Java 21 et plus, ainsi que Python 3.12 et plus, ne sont pas pris en charge officiellement par cette version.
On installe donc Java 17 et Python 3.11 **à côté** des versions existantes, sans les remplacer.

### 2. Installer Java 17 et Python 3.11 (PowerShell)
```powershell
winget install --id EclipseAdoptium.Temurin.17.JDK -e
winget install --id Python.Python.3.11 -e
```
Vérification :
```powershell
& "C:\Program Files\Eclipse Adoptium\jdk-17.0.21.10002-hotspot\bin\java.exe" -version
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" --version
```

### 3. Créer l'environnement virtuel et installer les bibliothèques
```powershell
cd C:\Users\HP\projet6_segmentation
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name projet6 --display-name "Python 3.11 (Projet 6 Spark)"
```

### 4. winutils (écriture de fichiers sous Windows)
Spark s'appuie sur les bibliothèques Hadoop pour écrire sur le disque.
Sous Windows, il lui faut `winutils.exe` et `hadoop.dll` (Hadoop 3.3.x, cohérent avec le client Hadoop 3.3.4 de PySpark 3.5).
Ces deux fichiers sont placés dans `hadoop/bin/`, avec pour source https://github.com/cdarlint/winutils (dossier `hadoop-3.3.6/bin`).

### 5. Variables d'environnement
**Inutile de modifier les variables système.** Le module `src/config_spark.py` fixe, pour le seul processus Python :
| Variable | Valeur | Rôle |
|---|---|---|
| `JAVA_HOME` | dossier du JDK 17 | force Java 17, même si le Java par défaut est plus récent |
| `HADOOP_HOME` | `projet6_segmentation/hadoop` | localise winutils.exe |
| `PYSPARK_PYTHON` / `PYSPARK_DRIVER_PYTHON` | python du venv | même interpréteur pour le driver et les workers |

Si ton JDK 17 est installé ailleurs, définis la variable `JAVA17_HOME` avant de lancer Jupyter.

### 6. Lancer Jupyter et vérifier
```powershell
.\.venv\Scripts\python.exe -m jupyter lab
```
Ouvre `notebooks/00_installation.ipynb`, choisis le noyau **Python 3.11 (Projet 6 Spark)** puis lance *Run All*.
La Spark UI est accessible sur http://localhost:4040 tant que la session est active.

## Notebooks et étapes

| Notebook | Étape(s) de l'énoncé | Produit principal |
|---|---|---|
| 00_installation | 0 — environnement | tests Spark, MLlib, applyInPandas |
| 01_exploration | 2 — chargement et EDA | fig02-fig07, outputs/eda_* |
| 02_nettoyage | 3 — nettoyage | data/processed/transactions_propres.parquet |
| 03_feature_engineering | 4 — variables client | data/processed/features_clients.parquet, docs/dictionnaire_variables.md |
| 04_pca | 5 — PCA | data/processed/features_pca.parquet |
| 05_kmeans | 6 — K-Means | data/processed/segments_kmeans.parquet |
| 06_dbscan_distribue | 8 — DBSCAN exact et distribué | data/processed/labels_dbscan.parquet |
| 07_comparaison_et_scalabilite | 9 et 10 — comparaison, passage à l'échelle | outputs/comparaison_*, scalabilite_* |
| 08_interpretation_recommandations | 7 et 11 — profils, noms, recommandations | outputs/segments_*, recommandations_* |

Le cas métier (étape 1) est dans `docs/cas_metier.md`. La checklist des critères d'acceptation est dans `docs/checklist_criteres.md`.
Pour régénérer le rapport et la présentation à partir des résultats, lancer `python rapport/generer_rapport.py` puis `python presentation/generer_presentation.py`.

## Contenu du dépôt GitHub
- **Inclus** : le fichier source `data/raw/online_retail_II.xlsx`, sa version Parquet, toutes les tables de `data/processed/`, les notebooks exécutés (avec leurs résultats), les figures, les tableaux, le rapport et les présentations.
- **Non inclus**, car volumineux ou régénérables :
  - l'environnement `.venv/`, qui se recrée avec `requirements.txt` ;
  - `data/raw/online_retail_II.csv` (105 Mo, au-dessus de la limite GitHub), recréé par `python src/conversion_donnees.py` ;
  - l'archive `.zip` d'origine.

## Données
1. Télécharger l'archive UCI : https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip
   (page du jeu : https://archive.ics.uci.edu/dataset/502/online+retail+ii, licence CC BY 4.0).
2. Extraire `online_retail_II.xlsx` dans `data/raw/`.
3. Lancer `.\.venv\Scripts\python.exe src\conversion_donnees.py`, ou simplement exécuter le notebook `01_exploration.ipynb`.
   Le script lit les deux feuilles (*Year 2009-2010* et *Year 2010-2011*), les empile, puis écrit `online_retail_II.csv` et `online_retail_II.parquet`.
4. Attention : les deux feuilles se recouvrent du 01/12/2010 au 09/12/2010, soit 22 523 lignes identiques.
   La fonction `fusionner_feuilles()` retire ce doublon. Après fusion, il reste 1 044 848 lignes.

## Solution de repli : Google Colab
À utiliser si l'installation locale échoue.
1. Envoie le dossier du projet sur Google Drive, puis monte le Drive dans Colab.
2. Exécute dans la première cellule :
```python
!apt-get -qq install -y openjdk-17-jdk-headless > /dev/null
!pip -q install pyspark==3.5.7 pyarrow scikit-learn seaborn openpyxl
from google.colab import drive; drive.mount('/content/drive')
%cd /content/drive/MyDrive/projet6_segmentation/notebooks
```
`config_spark.py` détecte Linux : il utilise alors `/usr/lib/jvm/java-17-openjdk-amd64` et n'a pas besoin de winutils.
Limites de Colab : environ 12 Go de RAM et 2 cœurs, et une session qui expire.
Les temps d'exécution de l'étape 10 ne sont donc pas comparables à ceux mesurés en local.

## Reproductibilité
La graine `SEED = 42` est définie dans `config_spark.py`. Elle est utilisée pour K-Means, l'échantillonnage, la PCA et la génération des données synthétiques.

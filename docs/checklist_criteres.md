# Checklist finale — critères d'acceptation du Projet 6

Chaque critère de l'énoncé est relié à l'étape, au notebook, aux figures et tableaux, et à la section du rapport (`rapport/rapport_TP.docx`) qui le satisfont.

| # | Critère d'acceptation | Étape / notebook | Preuves (figures, tableaux) | Section du rapport |
|---|---|---|---|---|
| 1 | Les variables construites sont justifiées par le cas métier | Étapes 1 et 4 — `docs/cas_metier.md`, `03_feature_engineering.ipynb` | fig01 (cas métier → variables), fig10, fig11 ; `docs/dictionnaire_variables.md` (colonnes « questions » et « justification métier ») ; `outputs/features_02_correlations_spearman.csv` | 1.3-1.4, 2.4, 4.3-4.5 |
| 2 | Le prétraitement et la normalisation sont correctement appliqués | Étapes 3 et 4 — `02_nettoyage.ipynb`, `03_feature_engineering.ipynb` | fig08, fig09 (nettoyage), fig12 (log1p / winsorisation), fig13 (StandardScaler vs MinMaxScaler) ; `outputs/nettoyage_01_avant_apres.csv`, `features_03_transformations.csv`, `features_04_parametres_standardisation.csv` ; contrôles `assert` (3.5) et vérification μ = 0, σ = 1 (4.6) | 3, 4 |
| 3 | K-Means est exécuté et les clusters sont interprétés | Étapes 6 et 7 — `05_kmeans.ipynb`, `08_interpretation_recommandations.ipynb` | fig18 (coude), fig19 (silhouette), fig20 (stabilité ARI), fig21 (segments), fig22-fig25 (profils, noms, parts du CA) ; `outputs/kmeans_*.csv`, `segments_*.csv` | 6, 7 |
| 4 | L'approche DBSCAN (ou son approximation) est techniquement expliquée et expérimentée | Étape 8 — `06_dbscan_distribue.ipynb`, `src/dbscan_distribue.py` | fig26 (k-distances), fig27 (sensibilité à eps), fig28 (schéma de l'algorithme), fig29 (résultats) ; `outputs/dbscan_02_validation_exact_vs_distribue.csv` (ARI = 1,000 dans les 6 configurations) | 8.2-8.6 |
| 5 | Les limites de passage à l'échelle sont discutées | Étapes 8.8 et 10 — `06_dbscan_distribue.ipynb`, `07_comparaison_et_scalabilite.ipynb` | fig32 (temps / volume, partitions), fig33 (déséquilibre de charge) ; `outputs/scalabilite_*.csv` ; dépendances et limites du DBSCAN distribué ; discussion « 100 M de clients sur YARN / Kubernetes » | 8.7, 10, 13 |
| 6 | Les métriques et méthodes de validation choisies sont justifiées | Étapes 6, 8 et 9 — `05`, `06`, `07` | tableau de justification des métriques (9.3) ; silhouette Spark vs euclidienne (6.2) ; ARI entre graines (6.3) et exact vs distribué (8.6) ; fig30, fig31 ; `outputs/comparaison_01_methodes.csv` | 6.4, 8.5, 9.3-9.5, 12 |
| 7 | Les résultats conduisent à des recommandations métier concrètes | Étape 11 — `08_interpretation_recommandations.ipynb` | fig34 (plan d'action priorisé) ; `outputs/recommandations_01_leviers_ciblage.csv`, `recommandations_02_par_segment.csv` (action, canal, fréquence, objectif, KPI), `recommandations_03_plan_action.csv` | 11, 14 |

## Exigences complémentaires de l'énoncé

| Exigence | Où |
|---|---|
| Agrégation des transactions (groupBy par client) | `src/features.py` (`construire_features`), notebook 03 § 4.2 |
| Normalisation des variables | Pipeline `VectorAssembler` + `StandardScaler(withMean=True, withStd=True)`, notebook 03 § 4.6 |
| K-Means avec Spark MLlib | `pyspark.ml.clustering.KMeans`, initialisation `k-means\|\|`, graine 42 (notebook 05) |
| Approximation distribuée de DBSCAN, avec dépendances et limites | `src/dbscan_distribue.py` ; notebook 06 § 8.5 et 8.8 ; bibliothèques existantes vérifiées (Apache Sedona, alitouka/spark_dbscan, irvingc/dbscan-on-spark) |
| Comparaison des approches | notebook 07 partie A ; rapport chapitres 9 et 12 |
| Intérêt de la PCA | notebook 04 ; rapport chapitre 5 (tableau intérêt / limites) |
| Reproductibilité (graine 42) | `src/config_spark.py` (SEED), K-Means, échantillonnages, données synthétiques |
| Livrables | `data/`, `docs/dictionnaire_variables.md`, `notebooks/00` à `08`, `src/`, `figures/` (fig00 à fig36), `outputs/`, `rapport/rapport_TP.docx`, `presentation/presentation.pptx`, `README.md` |

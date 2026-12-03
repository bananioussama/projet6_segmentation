"""
generer_rapport.py — Génère rapport/rapport_TP.docx à partir des figures (figures/) et des
tableaux de résultats (outputs/). Aucun chiffre n'est saisi à la main pour les tableaux : ils sont
lus dans les CSV produits par les notebooks. Exécution : python rapport/generer_rapport.py
"""

import math
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RACINE = Path(__file__).resolve().parents[1]
FIG, OUT = RACINE / "figures", RACINE / "outputs"
BLEU_TITRE = RGBColor(0x1F, 0x4E, 0x79)


def fr(x, d=0):
    """Nombre au format français."""
    if isinstance(x, str):
        return x
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def lire(nom):
    return pd.read_csv(OUT / nom, encoding="utf-8-sig")


# =============================================================================
# Mise en forme
# =============================================================================
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.2))
sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)

st = doc.styles
st["Normal"].font.name = "Calibri"
st["Normal"].font.size = Pt(11)
st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.1
for niveau, taille, avant in [(1, 17, 18), (2, 13.5, 14), (3, 11.5, 10)]:
    h = st[f"Heading {niveau}"]
    h.font.name = "Calibri"
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    h.font.size = Pt(taille)
    h.font.bold = True
    h.font.color.rgb = BLEU_TITRE
    h.paragraph_format.space_before = Pt(avant)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True


def _ombrage(element, couleur):
    pr = element.get_or_add_pPr() if hasattr(element, "get_or_add_pPr") else element
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), couleur)
    pr.append(shd)


def _bordure(paragraphe, couleur="1F4E79"):
    pPr = paragraphe._p.get_or_add_pPr()
    bord = OxmlElement("w:pBdr")
    for cote in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{cote}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "8")
        b.set(qn("w:space"), "4")
        b.set(qn("w:color"), couleur)
        bord.append(b)
    pPr.append(bord)


def _runs(par, texte):
    """Ajoute du texte avec **gras** et `code` en ligne."""
    for morceau in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)", texte):
        if not morceau:
            continue
        if morceau.startswith("**"):
            r = par.add_run(morceau[2:-2])
            r.bold = True
        elif morceau.startswith("*") and morceau.endswith("*") and len(morceau) > 2:
            r = par.add_run(morceau[1:-1])
            r.italic = True
        elif morceau.startswith("`"):
            r = par.add_run(morceau[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        else:
            par.add_run(morceau)
    return par


def T(texte, niveau):
    doc.add_heading(texte, level=niveau)


def P(texte, gras=False, italique=False, centre=False, taille=None):
    par = _runs(doc.add_paragraph(), texte)
    for r in par.runs:
        r.bold = r.bold or gras
        r.italic = italique
        if taille:
            r.font.size = Pt(taille)
    if centre:
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return par


def PUCES(items, style="List Bullet"):
    for it in items:
        par = _runs(doc.add_paragraph(style=style), it)
        par.paragraph_format.space_after = Pt(2)


def NUM(items):
    """Liste numérotée explicite : la numérotation repart de 1 à chaque liste."""
    for i, it in enumerate(items, start=1):
        par = _runs(doc.add_paragraph(), f"{i}.\t{it}")
        par.paragraph_format.left_indent = Cm(0.9)
        par.paragraph_format.first_line_indent = Cm(-0.6)
        par.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))
        par.paragraph_format.space_after = Pt(2)


def ETAPE(titre):
    """Sous-titre normalisé d'une section d'étape (1. Objectif, 2. Code...)."""
    T(titre, 3)


def CODE(texte):
    par = doc.add_paragraph()
    lignes = texte.strip("\n").split("\n")
    for i, l in enumerate(lignes):
        r = par.add_run(l)
        r.font.name = "Consolas"
        r.font.size = Pt(8.5)
        if i < len(lignes) - 1:
            r.add_break()
    _ombrage(par._p, "F2F2F2")
    par.paragraph_format.space_after = Pt(8)
    par.paragraph_format.left_indent = Cm(0.2)


def FIGURE(nom, legende, largeur=16.5):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(str(FIG / nom), width=Cm(largeur))
    par.paragraph_format.keep_with_next = True
    lg = doc.add_paragraph()
    lg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = lg.add_run(legende)
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)


CAPTURES = []


def CAPTURE(n, quoi, ou):
    CAPTURES.append((n, quoi, ou))
    par = doc.add_paragraph()
    r = par.add_run(f"[CAPTURE n° {n}] ")
    r.bold = True
    r.font.color.rgb = RGBColor(0xC5, 0x5A, 0x11)
    r2 = par.add_run(f"{quoi} — à insérer ici.")
    r2.font.size = Pt(9.5)
    _ombrage(par._p, "FFF4E8")
    _bordure(par, "C55A11")


def TABLEAU(entetes, lignes, largeurs=None, taille=8.5, alignements=None):
    t = doc.add_table(rows=1, cols=len(entetes))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, e in enumerate(entetes):
        cel = t.rows[0].cells[j]
        cel.text = ""
        r = cel.paragraphs[0].add_run(str(e))
        r.bold = True
        r.font.size = Pt(taille)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _ombrage(cel._tc.get_or_add_tcPr(), "1F4E79")
    for i, ligne in enumerate(lignes):
        cells = t.add_row().cells
        for j, v in enumerate(ligne):
            cells[j].text = ""
            par = cells[j].paragraphs[0]
            _runs(par, str(v))
            for r in par.runs:
                r.font.size = Pt(taille)
            if alignements and alignements[j] == "d":
                par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if i % 2 == 1:
                _ombrage(cells[j]._tc.get_or_add_tcPr(), "EEF3F8")
    if largeurs:
        for row in t.rows:
            for j, w in enumerate(largeurs):
                row.cells[j].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def SAUT():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def champ(par, instruction):
    r = par.add_run()
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instruction
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "Clic droit → Mettre à jour le champ"
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    r._r.append(f1)
    r._r.append(it)
    r._r.append(f2)
    r._r.append(t)
    r._r.append(f3)


# Pied de page : numéro de page
pied = sec.footer.paragraphs[0]
pied.alignment = WD_ALIGN_PARAGRAPH.CENTER
pied.add_run("Projet 6 — Segmentation des clients par Machine Learning non supervisé  ·  page ").font.size = Pt(8)
champ(pied, "PAGE")

# =============================================================================
# Données utilisées dans le texte (lues dans outputs/)
# =============================================================================
fusion = lire("eda_01_fusion_feuilles.csv")
vol = lire("eda_03_volumetrie.csv").set_index("indicateur").valeur
anonymes = lire("eda_08_clients_anonymes.csv")
annul = lire("eda_09_annulations.csv")
anom = lire("eda_10_anomalies.csv")
bilan = lire("nettoyage_01_avant_apres.csv")
appar = lire("nettoyage_02_appariement_annulations.csv")
stats_f = lire("features_01_statistiques.csv").set_index("variable")
transfo = lire("features_03_transformations.csv")
params_std = lire("features_04_parametres_standardisation.csv")
dico = lire("dictionnaire_variables.csv")
pca_var = lire("pca_01_variance_expliquee.csv")
pca_corr = lire("pca_03_correlations_variables_composantes.csv").set_index("variable")
pca_q = lire("pca_05_qualite_representation.csv").set_index("variable")
pca_conc = lire("pca_04_concentration_distances.csv")
km_grille = lire("kmeans_01_grille_k.csv")
km_stab = lire("kmeans_02_stabilite_ari.csv")
km_cmp = lire("kmeans_04_avec_sans_pca.csv")
km_tailles = lire("kmeans_05_tailles_segments.csv")
seg_med = lire("segments_01_profils_medians.csv").set_index("segment")
seg_syn = lire("segments_06_synthese_noms.csv").set_index("segment")
db_sens = lire("dbscan_01_sensibilite_eps.csv")
db_val = lire("dbscan_02_validation_exact_vs_distribue.csv")
db_prof = lire("dbscan_03_profils_groupes.csv").set_index("groupe")
db_param = lire("dbscan_00_parametres.csv").set_index("espace")
cmp_m = lire("comparaison_01_methodes.csv")
scal = lire("scalabilite_01_temps_volume.csv")
part = lire("scalabilite_02_partitions.csv")
cache = lire("scalabilite_03_cache.csv")
leviers = lire("recommandations_01_leviers_ciblage.csv")
reco = lire("recommandations_02_par_segment.csv")
plan = lire("recommandations_03_plan_action.csv")
NOMS = seg_syn.nom.to_dict()
EPS3 = float(db_param.loc["3D", "eps"])

# =============================================================================
# PAGE DE GARDE
# =============================================================================
logo = doc.add_paragraph()
logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
logo.add_run().add_picture(str(RACINE / "presentation" / "assets" / "logo_emsi_vert.png"), width=Cm(7.5))
doc.add_paragraph()
P("Module : Big Data", centre=True, taille=13, gras=True)
P("Année universitaire 2026-2027", centre=True, taille=12)
doc.add_paragraph()
titre = doc.add_paragraph()
titre.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = titre.add_run("Rapport de travaux pratiques — Projet 6")
r.bold, r.font.size, r.font.color.rgb = True, Pt(20), BLEU_TITRE
titre = doc.add_paragraph()
titre.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = titre.add_run("Segmentation des clients par Machine Learning non supervisé\net feature engineering avancé")
r.bold, r.font.size = True, Pt(16)
doc.add_paragraph()
P("Apache Spark (PySpark 3.5, MLlib) · K-Means · DBSCAN distribué · PCA", centre=True, italique=True, taille=12)
P("Jeu de données : Online Retail II (UCI Machine Learning Repository)", centre=True, italique=True, taille=11)
for _ in range(3):
    doc.add_paragraph()
P("Réalisé par :", centre=True, taille=13, gras=True)
for nom in ["BANANI Oussama", "ESSIFI Aymene", "LANOUARI Mouna", "ZIDANI Rihab"]:
    p_nom = P(nom, centre=True, taille=13)
    p_nom.paragraph_format.space_after = Pt(2)
SAUT()

# =============================================================================
# SOMMAIRE
# =============================================================================
T("Sommaire", 1)
par = doc.add_paragraph()
champ(par, 'TOC \\o "1-2" \\h \\z \\u')
SAUT()

# =============================================================================
# 1. INTRODUCTION ET CAS MÉTIER
# =============================================================================
T("1. Introduction et cas métier", 1)
T("1.1 Contexte et problématique", 2)
P("L'entreprise étudiée est un distributeur britannique qui vend **exclusivement en ligne** des articles cadeaux et de "
  "décoration. Une part importante de sa clientèle est constituée de **grossistes** : la base est donc mixte, B2B et B2C. "
  "L'équipe marketing adresse aujourd'hui les mêmes campagnes à tous les clients. Les clients à forte valeur reçoivent ainsi "
  "des remises inutiles, les clients qui décrochent ne sont pas repérés à temps, et grossistes et particuliers reçoivent "
  "le même discours.")
P("Les données ne contiennent **aucune catégorie de clients prédéfinie**. Les segments doivent donc être découverts à partir "
  "des comportements d'achat : c'est un problème d'**apprentissage non supervisé**. Le projet doit aussi être traité avec des "
  "outils **Big Data**, à savoir Apache Spark et sa bibliothèque MLlib, pour que la démarche reste applicable à une base "
  "beaucoup plus grande.")
FIGURE("fig00_pipeline_global.png", "Figure 0 — Pipeline global du projet (source : src/schemas.py)")
T("1.2 Objectif business et leviers d'action", 2)
P("**Objectif : augmenter la valeur client sur 12 mois, à budget marketing constant, en adaptant chaque campagne au segment "
  "visé.** Il se décline en trois leviers, complétés par deux cas particuliers :")
TABLEAU(["Levier", "Cible", "Effet attendu"], [
    ["Fidélisation", "clients récents, fréquents, à forte valeur", "préserver le CA, éviter les remises inutiles"],
    ["Réactivation", "bons clients dont l'activité baisse", "réduire l'attrition avant qu'elle soit définitive"],
    ["Montée en gamme", "clients réguliers à panier modeste ou à gamme étroite", "augmenter le panier et le nombre de références"],
    ["Accueil (complément)", "nouveaux clients", "transformer le 1er achat en 2ᵉ achat"],
    ["Comptes atypiques (complément)", "grossistes à très gros volumes", "suivi individuel par un chargé de comptes"],
], largeurs=[3.6, 6.2, 6.6])
T("1.3 Questions auxquelles la segmentation doit répondre", 2)
TABLEAU(["N°", "Question métier", "Décision éclairée"], [
    ["Q1", "Quels clients génèrent l'essentiel du CA ?", "protéger ces clients"],
    ["Q2", "Quels clients, autrefois actifs, n'achètent plus ?", "cibler la réactivation"],
    ["Q3", "Quels clients sont récents mais n'ont acheté qu'une ou deux fois ?", "parcours d'accueil"],
    ["Q4", "Quels clients achètent souvent, mais peu ou dans une gamme étroite ?", "montée en gamme, ventes croisées"],
    ["Q5", "Quels clients sont atypiques (grossistes, annulations) ?", "traitement individuel"],
    ["Q6", "Combien de segments sont exploitables ?", "dimensionner le plan de campagnes"],
    ["Q7", "Quel est le rythme d'achat de chaque segment ?", "fréquence de contact, moment de relance"],
], largeurs=[1.2, 9.2, 6])
T("1.4 Utilisateurs, contraintes et KPIs de succès", 2)
P("L'utilisateur principal est l'**équipe marketing / CRM**, qui demande **4 à 6 segments** nommables et décrits dans des unités "
  "compréhensibles. La direction commerciale utilise les parts de clients et de CA par segment. Les chargés de comptes ont besoin "
  "d'une liste des comptes atypiques, et l'équipe data d'un pipeline reproductible. Il en découle quatre contraintes : "
  "**interprétabilité**, **taille minimale** des segments, **stabilité** d'un recalcul à l'autre (mesurée par l'ARI) et "
  "**passage à l'échelle**.")
P("Les KPIs se mesurent par segment, contre un **groupe témoin** non contacté d'environ 10 % : taux de réachat à 90 jours, "
  "taux de réactivation, taux d'attrition, panier moyen, nombre de références par client, CA incrémental, ROI de la campagne "
  "et taux de désinscription.")
FIGURE("fig01_cas_metier.png", "Figure 1 — Du cas métier aux actions : chaîne de raisonnement (CAPTURE n° 6)")
CAPTURES.append((6, "Figure 1 (fichier figures/fig01_cas_metier.png, insérée directement)", "1.4"))
P("Chaque variable construite à l'étape 4 a été rattachée à au moins une de ces questions. Les segments attendus "
  "(Champions, Clients fidèles, Nouveaux, À risque, Perdus, Atypiques) ont été formulés comme des **hypothèses**, confrontées "
  "aux résultats au chapitre 7. Le texte complet du cas métier figure dans `docs/cas_metier.md`.")
SAUT()

# =============================================================================
# 2. DONNÉES
# =============================================================================
T("2. Environnement, données et dictionnaire des variables", 1)
T("2.1 Environnement technique (étape 0)", 2)
P("Sur la machine, les versions par défaut sont **Python 3.13 et Java 25**. Aucune des deux n'est prise en charge par "
  "PySpark 3.5, qui exige Python ≤ 3.11 et Java 8, 11 ou 17. Un environnement virtuel Python 3.11 et un JDK 17 (Temurin) "
  "ont donc été installés **à côté** des versions existantes. Le module `src/config_spark.py` force ces versions pour le seul "
  "processus Python, sans modifier la configuration de Windows.")
TABLEAU(["Composant", "Version", "Rôle"], [
    ["Python (venv)", "3.11.9", "interpréteur du driver et des workers"],
    ["Java", "OpenJDK 17.0.21 (Temurin)", "machine virtuelle de Spark"],
    ["PySpark", "3.5.7, mode local[*], 12 cœurs", "moteur distribué, MLlib"],
    ["pandas / NumPy / PyArrow", "2.2.3 / 1.26.4 / 16.1.0", "échanges Spark ↔ pandas (Arrow)"],
    ["scikit-learn", "1.5.2", "DBSCAN, métriques (silhouette, DB, CH, ARI)"],
    ["winutils.exe / hadoop.dll", "Hadoop 3.3.x", "écriture de fichiers sous Windows"],
], largeurs=[4.4, 5.2, 6.8])
CODE('''spark = (SparkSession.builder
         .appName("Projet6_Segmentation_Clients").master("local[*]")
         .config("spark.driver.memory", "8g")            # en local, le driver exécute aussi les tâches
         .config("spark.sql.shuffle.partitions", "24")   # 2 x 12 cœurs au lieu de 200 par défaut
         .config("spark.sql.execution.arrow.pyspark.enabled", "true")
         .getOrCreate())''')
P("`spark.sql.shuffle.partitions` vaut 200 par défaut, une valeur prévue pour un cluster. En local, elle créerait des centaines "
  "de micro-tâches : on vise environ 2 partitions par cœur. Le notebook `00_installation.ipynb` teste toutes les briques utilisées "
  "ensuite : agrégation, écriture Parquet, pipeline MLlib et `applyInPandas` avec scikit-learn. Le README décrit la procédure "
  "d'installation et la solution de repli Google Colab. La graine **SEED = 42** est fixée dans `config_spark.py`.")
CAPTURE(1, "Terminal PowerShell : `java -version` (Java 25 par défaut) puis le java.exe du JDK 17", "2.1")
CAPTURE(2, "Notebook 00, cellule 0.2 : versions des outils", "2.1")
CAPTURE(3, "Notebook 00, cellule 0.3 : version de Spark, master, shuffle.partitions, URL de la Spark UI", "2.1")
CAPTURE(4, "Spark UI (http://localhost:4040), onglet Jobs, pendant l'exécution du notebook 00", "2.1")
CAPTURE(5, "Notebook 00, sorties des tests 3 (Pipeline + K-Means) et 4 (applyInPandas + DBSCAN)", "2.1")

T("2.2 Source, fusion et conversion des données (étape 2)", 2)
P("Le jeu de données *Online Retail II* (UCI, n° 502, licence CC BY 4.0) est téléchargé depuis "
  "https://archive.ics.uci.edu/dataset/502/online+retail+ii. Il se présente sous la forme d'un classeur Excel à deux feuilles : "
  "*Year 2009-2010* et *Year 2010-2011*. Ses huit colonnes sont Invoice, StockCode, Description, Quantity, InvoiceDate, Price, "
  "Customer ID et Country. Spark ne lit pas le format Excel sans bibliothèque externe : le classeur est donc lu une seule fois "
  "par pandas, converti en CSV, puis relu par Spark avec un **schéma imposé** et enregistré en **Parquet**. Le Parquet est un "
  "format colonnaire et typé : 7,5 Mo, contre 110 Mo pour le CSV.")
P("**Contrôle de la fusion.** Les deux feuilles se **chevauchent** du 01/12/2010 au 09/12/2010. Les lignes de cette période "
  "figurent à l'identique dans les deux feuilles : `exceptAll` renvoie 0 ligne dans les deux sens. Un empilement naïf aurait "
  "donc compté deux fois ces neuf jours d'achats. La copie issue de la feuille 2009-2010 est retirée par `fusionner_feuilles()`.")
TABLEAU(["Étape de fusion", "Nombre de lignes"], [[r.etape, fr(r.nb_lignes)] for r in fusion.itertuples()],
        largeurs=[12, 4], alignements=["g", "d"])
CAPTURE(7, "Notebook 01, cellule 2.2 : printSchema(), nombre de lignes et show(5)", "2.2")
CAPTURE(8, "Notebook 01, cellules 2.3 : bornes des feuilles, test exceptAll (0 et 0) et tableau de fusion", "2.2")

T("2.3 Exploration des données (étape 2)", 2)
P(f"Après fusion, la base compte **{fr(int(vol['nb_lignes']))} lignes**, {fr(int(vol['nb_factures']))} factures, "
  f"**{fr(int(vol['nb_clients_identifies']))} clients identifiés**, {fr(int(vol['nb_codes_produit']))} codes produit et "
  f"{int(vol['nb_pays'])} pays, du 01/12/2009 au 09/12/2011. Tous les calculs sont faits par Spark. Seuls les agrégats sont "
  "rapatriés vers pandas pour être tracés : les histogrammes, par exemple, sont calculés en Spark sur une échelle logarithmique.")
FIGURE("fig02_valeurs_manquantes.png", "Figure 2 — Valeurs manquantes par colonne (notebook 01)", 14.5)
a = anonymes.set_index("indicateur").part_pct
P(f"**Clients anonymes.** `Customer ID` manque sur {fr(a.iloc[0], 1)} % des lignes, mais seulement sur {fr(a.iloc[1], 1)} % "
  f"des factures et {fr(a.iloc[2], 1)} % du CA. Ces achats ne peuvent être rattachés à aucun client : la segmentation "
  "couvrira donc environ 85 % du CA, ce qui constitue une limite de périmètre.")
FIGURE("fig03_distribution_quantites_prix.png", "Figure 3 — Distribution des quantités et des prix (échelle log, notebook 01)")
P("**Asymétrie et valeurs extrêmes.** La quantité médiane par ligne est de 3, le 99ᵉ centile de 100 et le maximum de 80 995. "
  "Les extrêmes sont des **commandes géantes annulées quelques minutes plus tard** (clients 16446 et 12346) ou des écritures "
  "comptables (codes M et B). En échelle logarithmique, les distributions ont une forme en cloche : elles sont proches d'une "
  "loi **log-normale**, ce qui justifiera `log1p` à l'étape 4.")
CAPTURE(9, "Notebook 01, cellule 2.6 : statistiques descriptives et lignes extrêmes (80 995 / C581484)", "2.3")
FIGURE("fig04_repartition_pays.png", "Figure 4 — Répartition géographique des ventes (notebook 01)")
P("Le Royaume-Uni représente 85 % du CA et 91 % des clients. Les clients étrangers sont plus « lourds » : l'Irlande génère "
  "659 k£ avec 5 clients seulement. C'est la signature des **grossistes** à l'export.")
FIGURE("fig05_top_produits.png", "Figure 5 — Produits les plus vendus (notebook 01)")
FIGURE("fig06_ca_mensuel.png", "Figure 6 — Évolution mensuelle du CA et des clients actifs (notebook 01)")
P("**Forte saisonnalité.** L'activité culmine en novembre (environ 1,5 M£) avant Noël, et touche son point bas en février. "
  "Décembre 2011 est incomplet, car les données s'arrêtent le 9. La Recency devra donc être interprétée par rapport au rythme "
  "d'achat de chaque client.")
FIGURE("fig07_anonymes_annulations.png", "Figure 7 — Transactions anonymes et annulations (notebook 01)")
c = annul.set_index("indicateur").part_pct
P(f"**Annulations.** Les factures « C » représentent {fr(c.iloc[0], 1)} % des lignes, mais {fr(c.iloc[2], 1)} % du montant "
  f"des ventes. Surtout, **{fr(c.iloc[3], 1)} % des clients identifiés** ont au moins une annulation : c'est un comportement "
  "différenciant, qu'il faut mesurer plutôt que supprimer.")
CAPTURE(10, "Notebook 01, cellule 2.11 : tableau des anomalies et des codes non produits", "2.3")
TABLEAU(["Constat", "Ampleur", "Décision (étape 3 ou 4)"], [
    ["Chevauchement des feuilles", "22 523 lignes en double", "traité à la fusion"],
    ["Customer ID manquant", "22,5 % des lignes, 15,1 % du CA", "suppression"],
    ["Annulations (C)", "1,8 % des lignes, 7,1 % du montant", "CA net + taux d'annulation"],
    ["Factures A, prix ≤ 0, quantités ≤ 0", "quasiment aucune avec client", "suppression"],
    ["Codes de service (POST, M, D…)", "62 codes", "liste explicite à exclure"],
    ["Doublons exacts", "11 812 lignes", "suppression"],
    ["Asymétrie log-normale", "toutes les grandeurs monétaires", "log1p (étape 4)"],
    ["Saisonnalité (pic de novembre)", "facteur ≈ 3", "lecture de la Recency (étapes 4, 7)"],
], largeurs=[5.4, 5.2, 5.8])
CAPTURE(11, "Notebook 01, tableau de synthèse 2.12 (cellule markdown rendue)", "2.3")

T("2.4 Dictionnaire des variables", 2)
P("Le dictionnaire complet (`docs/dictionnaire_variables.md`) est **généré par le code** de l'étape 4, à partir des valeurs "
  "calculées. Il reste ainsi cohérent avec les résultats. Il en est reproduit ici l'essentiel.")
TABLEAU(["Variable", "Formule", "Unité", "Q.", "Transformation", "Statut"],
        [[r.variable, r.formule, r.unite, r.questions, r.transformation, r.statut] for r in dico.itertuples()],
        largeurs=[2.4, 4.6, 1.6, 1.3, 3.2, 3.3], taille=7.5)
SAUT()

# =============================================================================
# 3. NETTOYAGE
# =============================================================================
T("3. Étape 3 — Nettoyage et prétraitement", 1)
ETAPE("3.1 Objectif")
P("Passer des 1 044 848 lignes fusionnées à une table de transactions **fiables et attribuables à un client**. On ne supprime "
  "que ce qui ne décrit pas un comportement d'achat. Les valeurs extrêmes **réelles**, comme les commandes de grossistes, "
  "sont conservées.")
ETAPE("3.2 Code (extrait — notebook 02, src/nettoyage.py)")
CODE('''df = appliquer_regle(df, 1, "Suppression des lignes sans Customer ID",
                     df.filter(F.col("Customer ID").isNotNull()))
df = appliquer_regle(df, 3, "Suppression des codes non produits",
                     df.filter(~est_code_non_produit()))        # liste explicite et commentée
df = appliquer_regle(df, 6, "Suppression des doublons exacts", df.dropDuplicates())

# Appariement exact vente / annulation (fenêtres + jointure, sans boucle sur le driver)
cle = ["Customer ID", "StockCode", "Price", "_q"]               # _q = |Quantity|
base = base.withColumn("_rang", F.row_number().over(
           Window.partitionBy(*cle, "TypeLigne").orderBy("InvoiceDate", "Invoice", "_id")))
paires = (annulations.join(ventes, on=cle + ["_rang"])
                     .filter(F.col("_date_vente") <= F.col("_date_annul")))''')
ETAPE("3.3 Résultats")
TABLEAU(["Règle", "Lignes avant", "Supprimées", "Lignes après", "Clients", "CA conservé"],
        [[f"R{r.n} — {r.regle}", fr(r.lignes_avant), fr(r.lignes_supprimees), fr(r.lignes_apres), fr(r.clients_apres),
          f"{fr(r.pct_ca_conserve, 1)} %"] for r in bilan.itertuples()],
        largeurs=[6.8, 2, 1.9, 2, 1.5, 1.9], alignements=["g", "d", "d", "d", "d", "d"])
FIGURE("fig08_bilan_nettoyage.png", "Figure 8 — Lignes supprimées par règle (notebook 02)")
CAPTURE(12, "Notebook 02, sorties des cellules R1 à R6 (une ligne par règle)", "3.3")
CAPTURE(13, "Notebook 02, cellule 3.3 : tableau « avant / après » complet", "3.3")
ap = appar.set_index(["TypeLigne", "Apparie"])
n_app = int(ap.loc[("annulation", True), "nb_lignes"])
n_res = int(ap.loc[("annulation", False), "nb_lignes"])
m_app = ap.loc[("annulation", True), "montant_abs"]
m_res = ap.loc[("annulation", False), "montant_abs"]
P(f"**Annulations.** Sur {fr(n_app + n_res)} lignes d'annulation, {fr(n_app)} ({fr(100 * n_app / (n_app + n_res), 1)} %) "
  f"compensent **exactement** une vente antérieure du même client : même produit, même prix et quantité opposée. Ces couples "
  f"représentent {fr(100 * m_app / (m_app + m_res), 1)} % du montant annulé. Les commandes géantes de l'étape 2 sont bien "
  "neutralisées.")
FIGURE("fig09_appariement_annulations.png", "Figure 9 — Annulations neutralisées par l'appariement (notebook 02)", 15)
CAPTURE(14, "Notebook 02, cellule 3.4 : tableau d'appariement et lignes des clients 16446 / 12346 (Apparie = true)", "3.3")
CAPTURE(15, "Notebook 02, cellule 3.5 : contrôles de qualité (« Tous les contrôles sont satisfaits ») et schéma", "3.3")
ETAPE("3.4 Explication")
PUCES([
    "**Pas d'imputation des Customer ID** : on ne peut pas deviner à quel client appartient un achat ; toute imputation inventerait des comportements.",
    "**Liste explicite de codes à exclure** plutôt qu'un motif « code non numérique », qui aurait supprimé de vrais produits (`DCGS…`, `PADS`).",
    "**Règles sans effet conservées (R2, R5)** : elles rendent le pipeline robuste pour une future extraction et prouvent que ces cas ont été contrôlés.",
    "**Annulations traitées en deux niveaux** : appariement exact (l'achat n'a pas eu lieu), puis déduction au niveau client des annulations résiduelles (retours partiels).",
    "**Contrôles automatiques (`assert`)** avant sauvegarde : aucun client manquant, prix > 0, signes cohérents, aucun doublon.",
])
ETAPE("3.5 Interprétation et lien avec le cas métier")
P("La table propre compte **794 183 lignes** (776 596 ventes et 17 587 annulations) et 5 875 clients. **5 839 clients** ont au "
  "moins une vente nette : c'est la population à segmenter. Grâce à l'appariement, un client n'est pas classé « gros "
  "acheteur » pour une commande qu'il a annulée, ce qui fiabilise le Monetary, la Frequency et le nombre de produits. Les "
  "annulations restent disponibles pour mesurer le **taux d'annulation** (question Q5).")
SAUT()

# =============================================================================
# 4. FEATURE ENGINEERING
# =============================================================================
T("4. Étape 4 — Feature engineering", 1)
ETAPE("4.1 Objectif")
P("Construire **une ligne par client**, avec des variables justifiées par le cas métier, puis les rendre exploitables par des "
  "algorithmes fondés sur des distances : sélection, traitement de l'asymétrie et normalisation.")
ETAPE("4.2 Code (extrait — src/features.py)")
CODE('''date_ref = transactions.agg(F.date_add(F.to_date(F.max("InvoiceDate")), 1)).first()[0]  # 2011-12-10
agg_ventes = ventes.groupBy("Customer ID").agg(
    F.max(jour).alias("DernierAchat"), F.min(jour).alias("PremierAchat"),
    F.countDistinct("Invoice").alias("Frequency"), F.countDistinct(jour).alias("NbJoursAchat"),
    F.sum("Montant").alias("MontantVentes"), F.countDistinct("StockCode").alias("NbProduits"))
f = (f.withColumn("Recency", F.datediff(ref, "DernierAchat"))
      .withColumn("Monetary", F.col("MontantVentes") + F.col("AnnulationsResiduelles"))
      .withColumn("PanierMoyen", F.col("Monetary") / F.col("Frequency")) ...)

pipeline = Pipeline(stages=[
    VectorAssembler(inputCols=VARIABLES_MODELE, outputCol="features_brutes"),
    StandardScaler(inputCol="features_brutes", outputCol="features", withMean=True, withStd=True)])''')
ETAPE("4.3 Résultats")
P("**Date de référence : 10/12/2011**, soit le jour de la dernière transaction plus un jour. Les Recency sont ainsi strictement "
  "positives, comme lors d'un recalcul en production le lendemain. Sept clients au CA net nul ou négatif sont exclus : "
  "**la population compte 5 832 clients**.")
CAPTURE(16, "Notebook 03, cellule 4.2 : clients exclus, top 5 des clients, contrôle des clients 16446 / 12346", "4.3")
FIGURE("fig10_distributions_variables.png", "Figure 10 — Distribution des 9 variables candidates (notebook 03)")
CAPTURE(17, "Notebook 03, cellule 4.3 : tableau des statistiques et des asymétries", "4.3")
FIGURE("fig11_correlations_spearman.png", "Figure 11 — Corrélations de Spearman (notebook 03)", 13.5)
P("Une seule paire dépasse le seuil de redondance |ρ| ≥ 0,9 : **Monetary et QuantitéTotale (ρ = 0,95)**. On écarte la "
  "QuantitéTotale, car une somme d'unités additionne des produits hétérogènes. NbPays est quasi constant (12 clients sur "
  "5 832 ont plus d'un pays) et est écarté. Les variables HorsRU et PaysPrincipal sont conservées pour **décrire** les "
  "segments, pas pour les former : une variable binaire standardisée dominerait les distances.")
TABLEAU(["Variable du modèle", "Transformation", "Asymétrie brute", "Asymétrie après"],
        [[r.variable_modele, r.transformation, fr(r.asymetrie_brute, 2), fr(r.asymetrie_apres, 2)] for r in transfo.itertuples()],
        largeurs=[5.2, 4, 3.4, 3.4], alignements=["g", "g", "d", "d"])
FIGURE("fig12_variables_transformees.png", "Figure 12 — Les 8 variables du modèle après transformation (notebook 03)")
CAPTURE(18, "Notebook 03, cellule 4.5 : tableau des transformations et ligne « r = 0.9929 »", "4.3")
FIGURE("fig13_normalisation.png", "Figure 13 — StandardScaler et MinMaxScaler (notebook 03)")
CAPTURE(19, "Notebook 03, cellule 4.6 : paramètres μ/σ, vérification moyenne 0 / écart-type 1, comparaison Standard / MinMax", "4.3")
ETAPE("4.4 Explication")
PUCES([
    "**log1p**, c'est-à-dire log(1 + x), transforme une échelle multiplicative en échelle additive et reste défini en 0. Il ramène l'asymétrie de 6 à 27 sous 1 pour Frequency, Monetary, Panier, NbProduits et Délai.",
    "**Pas de log pour Recency et Ancienneté** : leur asymétrie est déjà inférieure à 1, et un log porterait celle de l'ancienneté de −0,61 à −2,02.",
    "**Winsorisation au p99 du taux d'annulation** : la variable est bornée et nulle pour 59 % des clients, donc log1p n'aurait presque aucun effet. 58 clients sont plafonnés. On **ne winsorise pas** les autres variables : les gros clients doivent rester repérables.",
    "**Normaliser est indispensable.** Sans normalisation, l'écart-type de la Recency (208 j) contre celui de log(1+Fréquence) (0,81) donnerait à la Recency un poids environ **67 000 fois** plus grand dans la distance euclidienne au carré.",
    "**StandardScaler plutôt que MinMaxScaler.** MinMax dépend de 2 clients extrêmes : les variances obtenues varient alors d'un facteur 13 (de 0,007 à 0,091), ce qui pondère inégalement les variables. Le centrage `withMean=True` est en outre un prérequis de la PCA Spark.",
    "**Délai imputé** pour les 1 661 clients qui n'ont acheté qu'un seul jour : on leur attribue leur ancienneté, borne inférieure du délai réel.",
])
ETAPE("4.5 Interprétation et lien avec le cas métier")
P("La Recency est **bimodale**. Une seconde bosse apparaît vers 370 à 430 jours : ce sont des clients de la saison de Noël "
  "2010 qui ne sont pas revenus en 2011, la cible de la réactivation (Q2). Les plus gros clients sont des comptes à l'export "
  "(Pays-Bas, Irlande), c'est-à-dire les grossistes (Q5). Point d'attention pour la suite : par construction, "
  "Panier = Monetary / Fréquence, d'où **log M ≈ log F + log P (r = 0,993)**. Cette redondance à trois variables est invisible "
  "dans une matrice de corrélation par paires ; elle sera traitée par la PCA.")
SAUT()

# =============================================================================
# 5. PCA
# =============================================================================
T("5. Étape 5 — Réduction de dimensionnalité (PCA)", 1)
ETAPE("5.1 Objectif")
P("Mesurer la variance portée par chaque composante, choisir le nombre de composantes, interpréter les axes et visualiser "
  "les clients. Il s'agit aussi de discuter l'intérêt de la PCA (visualisation, redondances, bruit, temps de calcul, "
  "malédiction de la dimension) et ses limites.")
ETAPE("5.2 Code (extrait — notebook 04)")
CODE('''pca_complete = PCA(k=8, inputCol="features", outputCol="pca_complete").fit(clients)
ratio = pca_complete.explainedVariance.toArray()          # part de variance de chaque composante
loadings = pd.DataFrame(pca_complete.pc.toArray(), index=VARIABLES_MODELE)
correlations = loadings * np.sqrt(ratio * 8)              # corrélation variable / composante
modele_pca = PCA(k=4, inputCol="features", outputCol="features_pca").fit(clients)''')
ETAPE("5.3 Résultats")
TABLEAU(["Composante", "Valeur propre λ", "Variance (%)", "Cumul (%)"],
        [[r.composante, fr(r.valeur_propre, 3), fr(r.variance_expliquee_pct, 2), fr(r.variance_cumulee_pct, 2)]
         for r in pca_var.itertuples()], largeurs=[3.5, 4, 4, 4], alignements=["g", "d", "d", "d"])
FIGURE("fig14_pca_variance_expliquee.png", "Figure 14 — Éboulis des valeurs propres et variance cumulée (notebook 04)")
CAPTURE(20, "Notebook 04, cellules 5.1 et 5.2 : variance expliquée, k80 / k90 / Kaiser, « K_PCA = 4 »", "5.3")
P(f"**Choix de k = 4 ({fr(pca_var.variance_cumulee_pct.iloc[3], 1)} % de la variance).** C'est le plus petit k qui dépasse "
  "80 %. Le critère de Kaiser (λ > 1) n'en garderait que 3 (77,5 %), mais il est trop strict avec 8 variables. La variante de "
  "Jolliffe (λ > 0,7) retient 4 composantes. L'argument décisif est la **qualité de représentation** : avec 3 composantes, le "
  f"panier et le taux d'annulation ne sont représentés qu'à {fr(100 * pca_q.loc['log_PanierMoyen', 'cos2_3_composantes'], 0)} % "
  f"et {fr(100 * pca_q.loc['TauxAnnulation_w', 'cos2_3_composantes'], 0)} %, contre "
  f"{fr(100 * pca_q.loc['log_PanierMoyen', 'cos2_4_composantes'], 1)} % et "
  f"{fr(100 * pca_q.loc['TauxAnnulation_w', 'cos2_4_composantes'], 1)} % avec 4.")
FIGURE("fig15_pca_loadings.png", "Figure 15 — Loadings des 8 composantes (notebook 04)", 15)
FIGURE("fig16_pca_cercles_correlations.png", "Figure 16 — Cercles des corrélations (notebook 04)")
TABLEAU(["Axe", "Variance", "Variables les plus corrélées", "Lecture métier"], [
    ["CP1", "44,6 %", "Monetary 0,96 · Fréquence 0,89 · Nb produits 0,84 ; Recency −0,62 · Délai −0,61", "Valeur et intensité de la relation"],
    ["CP2", "19,3 %", "Ancienneté −0,89 · Recency −0,59 · Délai −0,56", "Cycle de vie (nouveaux ↔ anciens inactifs)"],
    ["CP3", "13,6 %", "Taux d'annulation 0,79 · Panier −0,55", "Annulations sur de petits paniers"],
    ["CP4", "11,0 %", "Panier 0,61 · Taux d'annulation 0,59", "Gros paniers avec annulations"],
], largeurs=[1.4, 1.8, 7.8, 5.4])
CAPTURE(21, "Notebook 04, cellule 5.3 : corrélations variables / composantes et qualité (cos²) à 3 et 4 composantes", "5.3")
P("**La PCA révèle la redondance de l'étape 4.** La CP8 ne porte que 0,03 % de la variance. Ses coefficients (+0,76 sur log M, "
  "−0,50 sur log F, −0,40 sur log P) ont un **cosinus de 0,996** avec la direction théorique (σ_M, −σ_F, −σ_P) déduite de "
  "l'identité Panier = Monetary / Fréquence.")
CAPTURE(22, "Notebook 04, cellule de la CP8 : loadings, direction théorique, « Cosinus … 0.996 »", "5.3")
FIGURE("fig17_pca_projection_clients.png", "Figure 17 — Projection des clients sur le premier plan factoriel (notebook 04)")
TABLEAU(["Espace", "Dimension", "Contraste relatif médian", "Distance au plus proche voisin (médiane)"],
        [[r.espace, r.dimension, fr(r.contraste_relatif_median, 1), fr(r.distance_plus_proche_voisin_mediane, 2)]
         for r in pca_conc.itertuples()], largeurs=[5.4, 2.2, 4, 4.8], alignements=["g", "d", "d", "d"])
CAPTURE(23, "Notebook 04, cellule 5.5 : tableau de concentration des distances (8D / 4D / 3D / 2D)", "5.3")
ETAPE("5.4 Explication")
P("Les composantes sont les vecteurs propres de la matrice de corrélation, et chaque valeur propre est la variance portée par "
  "sa composante. La PCA Spark calcule la matrice de covariance (8 × 8) de façon distribuée et la diagonalise sur le driver. "
  "Sa méthode `transform` **ne recentre pas** les données, d'où l'importance de `withMean=True`. La **malédiction de la "
  "dimension** se mesure ici : le contraste relatif (d_max − d_min) / d_min passe de 17,8 en 8D à 31,2 en 4D et 108 en 2D. "
  "Les voisinages sont donc bien plus discriminants en faible dimension, ce qui est essentiel pour DBSCAN.")
ETAPE("5.5 Interprétation, intérêt et limites")
TABLEAU(["Intérêt de la PCA", "Constat"], [
    ["Visualisation", "carte lisible : valeur (CP1) × cycle de vie (CP2), 63,9 % de la variance"],
    ["Suppression des redondances", "CP8 = log M − log F − log P, éliminée (cosinus 0,996)"],
    ["Réduction du bruit", "les composantes écartées ne portent que 11,5 % de la variance"],
    ["Accélération", "O(n·k·d) : d divisé par 2 pour K-Means (mesuré à l'étape 6)"],
    ["Malédiction de la dimension", "contraste des distances × 1,8 (4D) à × 6 (2D) ; grille DBSCAN viable"],
], largeurs=[5, 11.4])
P("**Limites** : une composante n'a pas de sens métier direct, d'où des profils toujours décrits avec les variables d'origine. "
  "La PCA perd une partie de l'information (11,5 % à k = 4), ne capte que des relations linéaires, et une composante de forte "
  "variance n'est pas forcément la plus séparatrice. La projection montre un **continuum** plutôt que des groupes séparés : on "
  "peut donc s'attendre à une silhouette modérée.")
SAUT()

# =============================================================================
# 6. K-MEANS
# =============================================================================
T("6. Étape 6 — K-Means avec Spark MLlib", 1)
ETAPE("6.1 Objectif")
P("Segmenter les clients avec K-Means (MLlib), en choisissant k selon des critères statistiques (coude, silhouette), de "
  "**stabilité** (ARI entre graines) et métier (4 à 6 segments), puis comparer les versions avec et sans PCA.")
ETAPE("6.2 Code (extrait — notebook 05)")
CODE('''for k in range(2, 11):
    modele = KMeans(k=k, seed=42, featuresCol=col, initMode="k-means||", maxIter=100).fit(clients)
    wssse = modele.summary.trainingCost                                  # méthode du coude
    sil = ClusteringEvaluator(featuresCol=col, predictionCol="cluster").evaluate(modele.transform(clients))

# Stabilité : 10 graines, ARI entre les 45 paires de partitions
partitions = [ajuster(col, k, g)[1] for g in [42, 1, 7, 13, 21, 99, 123, 777, 2024, 31415]]
aris = [adjusted_rand_score(partitions[a], partitions[b]) for a in range(10) for b in range(a + 1, 10)]''')
ETAPE("6.3 Résultats")
FIGURE("fig18_kmeans_coude.png", "Figure 18 — Méthode du coude (notebook 05)")
FIGURE("fig19_kmeans_silhouette.png", "Figure 19 — Silhouette selon k (notebook 05)")
CAPTURE(24, "Notebook 05, cellule 6.2 : tableau de la grille k = 2 à 10 (WSSSE, silhouettes, plus petit cluster)", "6.3")
st5 = km_stab[km_stab.k.between(3, 7)]
TABLEAU(["Espace", "k", "ARI moyen", "ARI minimum", "Paires ARI > 0,9"],
        [[r.espace, r.k, fr(r.ari_moyen, 3), fr(r.ari_min, 3), f"{fr(r.part_paires_ari_sup_0_9, 0)} %"] for r in st5.itertuples()],
        largeurs=[5.6, 1.2, 2.6, 2.6, 3.4], alignements=["g", "d", "d", "d", "d"])
FIGURE("fig20_kmeans_stabilite_ari.png", "Figure 20 — Stabilité des partitions : ARI entre 10 graines (notebook 05)")
CAPTURE(25, "Notebook 05, cellule 6.3 : tableau de stabilité (ARI)", "6.3")
P("**Choix de k = 5.** La silhouette est maximale à k = 4, mais **k = 4 est instable** : la distribution de ses ARI est "
  "bimodale, avec des paires autour de 1 et d'autres autour de 0,47. Il existe donc deux optima locaux, et la graine décide "
  "lequel est atteint. **k = 5 est le seul k parfaitement stable** (ARI ≥ 0,98 pour toutes les paires). Au-delà de 5, le gain "
  "d'inertie par cluster supplémentaire est divisé par deux, et k = 5 respecte la plage métier. On accepte une silhouette un peu "
  "plus basse en échange de la **reproductibilité**, condition indispensable au suivi des KPIs par segment.")
TABLEAU(["Version (k = 5)", "Dim.", "Silhouette Spark", "Silhouette euclid.", "ARI entre graines", "Durée médiane", "Itérations"],
        [[r.version, r.dimension, fr(r.silhouette_spark, 3), fr(r.silhouette_euclidienne, 3), fr(r.ari_moyen_entre_graines, 3),
          f"{fr(r.duree_mediane_s, 2)} s", r.iterations] for r in km_cmp.itertuples()],
        largeurs=[4.6, 1, 2.2, 2.2, 2.2, 2.2, 1.8], alignements=["g", "d", "d", "d", "d", "d", "d"])
P("Les partitions avec et sans PCA se ressemblent fortement (**ARI = 0,912**) : seuls des clients situés à la frontière de "
  "deux segments changent d'affectation. **Le modèle retenu est K-Means avec PCA (4 composantes), k = 5.** Il sépare mieux "
  "les clients dans son propre espace (silhouette euclidienne 0,292 contre 0,245). Dans l'espace complet des 8 variables, la "
  "qualité des deux versions est identique (chapitre 9). Le choix repose donc sur trois autres arguments : la suppression de la "
  "redondance, moins d'itérations, et le même espace de travail que DBSCAN, pour une stabilité équivalente.")
CAPTURE(26, "Notebook 05, cellule 6.5 : comparaison avec / sans PCA, ARI = 0.912 et tableau croisé", "6.3")
FIGURE("fig21_kmeans_segments_pca.png", "Figure 21 — Segments K-Means dans les plans factoriels et tailles (notebook 05)")
TABLEAU(["Segment", "Clients", "Part des clients"],
        [[f"S{r.segment}", fr(r.nb_clients), f"{fr(r.part_clients_pct, 1)} %"] for r in km_tailles.itertuples()],
        largeurs=[3, 3, 3], alignements=["g", "d", "d"])
CAPTURE(27, "Notebook 05, cellule 6.6 : tailles des segments et centres en écarts-types", "6.3")
ETAPE("6.4 Explication")
FIGURE("fig35_kmeans_explication.png", "Figure 35 — Principe de K-Means en 4 étapes, sur des données fictives "
       "(source : src/schemas.py)")
P("K-Means minimise l'inertie intra-classe par l'algorithme de Lloyd, qui alterne affectation au centre le plus proche et "
  "recalcul des centres. Chaque itération coûte O(n·k·d) et se distribue naturellement : un *map* local, puis un *reduce* de "
  "k × d valeurs. L'initialisation **k-means||** (Bahmani et al., 2012) est la version parallèle de k-means++. K-Means ne "
  "garantit qu'un optimum local, d'où l'étude de stabilité. Spark calcule la silhouette avec la distance euclidienne **au "
  "carré**, ce qui permet un calcul en O(n·k). La silhouette euclidienne classique (scikit-learn), plus sévère, sert aux "
  "comparaisons entre méthodes.")
ETAPE("6.5 Interprétation et lien avec le cas métier")
P("Les silhouettes euclidiennes restent modestes (0,25 à 0,33), signe d'une structure « faible » au sens de Kaufman et "
  "Rousseeuw. C'est cohérent avec le continuum observé en PCA : les segments sont des **zones d'un nuage continu**. Le petit "
  "segment S3 (3,5 %) n'apparaît séparé que dans le plan CP3 × CP4, ce qui justifie a posteriori la 4ᵉ composante. "
  "L'interprétation métier détaillée fait l'objet du chapitre suivant.")
SAUT()

# =============================================================================
# 7. INTERPRÉTATION
# =============================================================================
T("7. Étape 7 — Interprétation des segments K-Means", 1)
ETAPE("7.1 Objectif")
P("Décrire les segments avec les **variables d'origine**, en jours, factures et livres sterling, puis leur donner un **nom "
  "métier** avec leur part de clients et de chiffre d'affaires.")
ETAPE("7.2 Code (extrait — notebook 08)")
CODE('''medianes = d.groupby("segment")[list(VARS)].median()        # profil typique (robuste)
ecarts = 100 * (d.groupby("segment")[list(VARS)].mean() / d[list(VARS)].mean() - 1)
radar = rang centile de la médiane du segment dans la distribution de tous les clients
NOMS = {1: "Champions", 2: "Réguliers à risque", 3: "Clients à retours fréquents",
        4: "Nouveaux clients", 5: "Clients perdus"}''')
ETAPE("7.3 Résultats")
TABLEAU(["Segment", "Recency (j)", "Factures", "CA net (£)", "Panier (£)", "Produits", "Ancienneté (j)", "Délai (j)", "Taux annul."],
        [[f"S{s}", fr(r.Recency), fr(r.Frequency), fr(r.Monetary), fr(r.PanierMoyen), fr(r.NbProduits), fr(r.Anciennete),
          fr(r.DelaiMoyenAchats), fr(r.TauxAnnulation, 2)] for s, r in seg_med.iterrows()],
        largeurs=[1.5, 1.8, 1.6, 1.9, 1.8, 1.6, 2.2, 1.6, 1.8], taille=8, alignements=["g"] + ["d"] * 8)
P("*Tableau : profils médians par segment (outputs/segments_01_profils_medians.csv).*", italique=True, taille=9)
CAPTURE(28, "Notebook 08, cellule 7.1 : médianes, moyennes et composition des segments", "7.3")
FIGURE("fig22_segments_heatmap_ecarts.png", "Figure 22 — Écarts relatifs à la moyenne globale (notebook 08)")
FIGURE("fig23_segments_boxplots.png", "Figure 23 — Distributions par segment (notebook 08)")
FIGURE("fig24_segments_radar.png", "Figure 24 — Radar des profils (notebook 08)")
TABLEAU(["Segment", "Nom métier", "Clients", "Part clients", "CA net (£)", "Part du CA", "Indice de valeur"],
        [[f"S{s}", r.nom, fr(r.nb_clients), f"{fr(r.part_clients_pct, 1)} %", fr(r.ca_net_total), f"{fr(r.part_ca_pct, 1)} %",
          fr(r.indice_valeur, 2)] for s, r in seg_syn.iterrows()],
        largeurs=[1.5, 4.2, 1.7, 2, 2.6, 2, 2.4], alignements=["g", "g", "d", "d", "d", "d", "d"])
FIGURE("fig25_segments_part_clients_ca.png", "Figure 25 — Part des clients et part du CA par segment (notebook 08)")
CAPTURE(29, "Notebook 08, cellule 7.5 : tableau des noms, parts de clients et de CA", "7.3")
ETAPE("7.4 Explication")
P("La **médiane** décrit le client typique, alors que la moyenne est tirée par quelques gros clients. La heatmap compare les "
  "moyennes à la moyenne globale (attention : un écart positif de Recency signifie un client **moins** actif). Le radar place "
  "la médiane de chaque segment dans la distribution de tous les clients (rang centile ; 50 = client médian). Recency et délai "
  "y sont inversés, pour que « vers l'extérieur » signifie « plus engagé ».")
ETAPE("7.5 Interprétation et lien avec le cas métier")
PUCES([
    "**S1 — Champions** (22,8 % des clients, **76,9 % du CA**) : achat récent (23 j), 12 factures, 4 463 £, 169 références, une commande environ tous les 53 jours. C'est le cœur de la valeur (Q1).",
    "**S2 — Réguliers à risque** (31,7 %, 14,6 % du CA) : profil moyen, mais Recency (152 j) **supérieure** à leur délai habituel (132 j). Leur dernier achat remonte à juillet 2011 : ils ont **manqué la haute saison** (Q2).",
    "**S3 — Clients à retours fréquents** (3,5 %, 1,4 % du CA) : tous ont annulé au moins une commande, avec un taux d'annulation médian de 21 % (+1 280 % par rapport à la moyenne) (Q5).",
    "**S4 — Nouveaux clients** (20,1 %, 5,0 % du CA) : 95 jours d'ancienneté, recrutés pendant la saison 2011 ; 43 % n'ont encore acheté qu'une fois (Q3).",
    "**S5 — Clients perdus** (21,8 %, 2,0 % du CA) : dernier achat il y a 449 jours (septembre 2010), 80 % n'ont acheté qu'une fois.",
])
P("Ces résultats **confirment** quatre des hypothèses du cas métier : Champions, À risque, Nouveaux et Perdus. Deux écarts "
  "apparaissent. D'une part, les **grossistes ne forment pas un segment K-Means** : trop peu nombreux pour attirer un centre, "
  "ils sont absorbés par les Champions, et c'est DBSCAN qui les isole (chapitre 8). D'autre part, les « fidèles de valeur "
  "moyenne » sont regroupés avec les « à risque » dans S2 ; un indicateur individuel les distingue (chapitre 11). La valeur est "
  "très concentrée : 22,8 % des clients réalisent 76,9 % du CA.")
SAUT()

# =============================================================================
# 8. DBSCAN
# =============================================================================
T("8. Étape 8 — DBSCAN et approximation distribuée", 1)
ETAPE("8.1 Objectif")
P("Étudier DBSCAN, choisir ses paramètres de façon justifiée, et proposer une implémentation **distribuée sur Spark** "
  "(`src/dbscan_distribue.py`), validée contre le DBSCAN exact de scikit-learn.")
ETAPE("8.2 Théorie de DBSCAN")
P("DBSCAN (Ester et al., 1996) définit un cluster comme une région dense. Ses deux paramètres sont **eps**, le rayon du "
  "voisinage, et **minPts**, le nombre minimal de points dans ce voisinage. Un **point cœur** a au moins minPts voisins. Un "
  "**point frontière** n'est pas un point cœur, mais il est voisin d'un point cœur. Les autres points sont du **bruit** "
  "(label −1). Les points cœurs connectés de proche en proche forment un cluster.")
FIGURE("fig36_dbscan_explication.png", "Figure 36 — Principe de DBSCAN : point cœur, point frontière et bruit, "
       "sur des données fictives (source : src/schemas.py)")
TABLEAU(["Avantages", "Inconvénients"], [
    ["Nombre de clusters déterminé automatiquement", "Très sensible à eps"],
    ["Clusters de forme arbitraire, non convexes", "Une seule densité de référence (densités variables mal gérées)"],
    ["Détection native des atypiques (bruit)", "Malédiction de la dimension (concentration des distances)"],
    ["Déterministe pour les points cœurs", "Complexité O(n²) dans le pire cas ; O(n log n) avec un kd-tree en faible dimension"],
], largeurs=[8.2, 8.2])
P("**Pourquoi DBSCAN n'est pas dans MLlib.** K-Means se réduit à un *map* (affectation locale) suivi d'un *reduce* (k "
  "vecteurs). DBSCAN, lui, exige les **voisins** de chaque point, où qu'ils soient. Avec un partitionnement par hachage, ces "
  "voisins sont dispersés dans toutes les partitions. De plus, les clusters **traversent** les partitions et doivent être "
  "fusionnés, et l'expansion d'un cluster est un parcours séquentiel. La solution classique (MR-DBSCAN, He et al., 2011) "
  "repose sur un partitionnement **spatial** avec une marge de largeur eps, suivi d'une **fusion** des clusters locaux.")
ETAPE("8.3 Choix des paramètres")
P(f"On travaille dans l'espace PCA en 2D et en 3D. **minPts = 2·d** (Sander et al., 1998), soit 4 en 2D et 6 en 3D. eps est "
  f"choisi au **genou de la courbe des k-distances** (k = minPts), repéré comme le point le plus éloigné de la corde : "
  f"**eps = {fr(float(db_param.loc['2D', 'eps']), 3)} en 2D** et **eps = {fr(EPS3, 3)} en 3D**. La configuration principale "
  "est la 3D : elle conserve 77,5 % de la variance, dont la CP3 qui porte le taux d'annulation.")
FIGURE("fig26_dbscan_k_distances.png", "Figure 26 — Courbes des k-distances (notebook 06)")
FIGURE("fig27_dbscan_sensibilite_eps.png", "Figure 27 — Sensibilité de DBSCAN à eps (notebook 06)")
CAPTURE(30, "Notebook 06, cellule 8.3 : valeurs de eps au genou et tableau de sensibilité", "8.3")
ETAPE("8.4 DBSCAN exact (référence) et approximation distribuée")
P("Avec 5 832 clients en 3D, le DBSCAN exact de scikit-learn s'exécute en quelques dizaines de millisecondes : il sert de "
  "**référence**. L'implémentation distribuée suit quatre étapes :")
NUM([
    "**Grille** : cellules hypercubiques de côté ≥ 2·eps (4·eps par défaut), d'origine le coin de la boîte englobante.",
    "**Marge eps** : une UDF et un `explode` copient chaque point dans les cellules voisines situées à moins de eps. Chaque cellule étendue contient ainsi tout le ε-voisinage de ses points « maison ».",
    "**DBSCAN local** : `groupBy(\"cellule\").applyInPandas(...)` exécute scikit-learn en parallèle dans les workers.",
    "**Fusion Union-Find** : deux clusters locaux qui partagent un **point cœur global** (statut lu dans sa cellule maison, donc exact) sont unis. La correspondance est ensuite diffusée (`broadcast`).",
])
CODE('''copies = (df.select(F.col(col_id).alias("id"), *colonnes)
            .withColumn("c", F.explode(affecter(*colonnes))))        # maison + cellules de la marge
def dbscan_local(pdf):                                              # exécuté dans les workers
    modele = DBSCAN(eps=eps, min_samples=min_samples).fit(pdf[colonnes].to_numpy())
    ...
locaux = copies.groupBy("cellule").applyInPandas(dbscan_local, schema=schema_local)
aretes = (dans_cluster.filter("coeur").groupBy("id")
              .agg(F.collect_set("cluster_local").alias("cl")).filter(F.size("cl") > 1))
uf = UnionFind();  [uf.unir(cl[0], autre) for cl in aretes for autre in cl[1:]]''')
P("**Pourquoi le résultat est exact.** Sur un sous-ensemble de points, on ne peut que **sous-estimer** le nombre de voisins : "
  "un point cœur local est donc toujours un point cœur global. Par ailleurs, toute chaîne de points cœurs qui traverse une "
  "frontière laisse un point cœur dans la marge de la cellule voisine, ce qui déclenche la fusion. Seule l'affectation des "
  "points frontière ambigus peut différer, mais elle est déjà arbitraire dans DBSCAN.")
FIGURE("fig28_schema_dbscan_distribue.png", "Figure 28 — Schéma de l'algorithme distribué (notebook 06)")
CAPTURE(31, "Notebook 06, cellule 8.4 : résultats du DBSCAN exact 2D et 3D", "8.4")
CAPTURE(32, "Notebook 06, cellule 8.5 : statistiques du DBSCAN distribué (cellules, réplication, fusions)", "8.4")
ETAPE("8.5 Validation de l'approximation")
TABLEAU(["Méthode", "Cellule", "Clusters", "Bruit", "Cellules", "Réplication", "Pts/cellule max", "ARI", "Durée"],
        [[r.methode, r.taille_cellule if isinstance(r.taille_cellule, str) else "—", r.nb_clusters, f"{fr(r.bruit_pct, 1)} %",
          fr(r.nb_cellules), f"×{fr(r.facteur_replication, 1)}", fr(r.points_par_cellule_max), fr(r.ari_tous, 3),
          f"{fr(r.duree_s, 2)} s"] for r in db_val.itertuples()],
        largeurs=[4.4, 1.3, 1.3, 1.3, 1.4, 1.7, 1.8, 1.2, 1.5], taille=7.5, alignements=["g"] + ["d"] * 8)
P("Le DBSCAN distribué **reproduit exactement** le DBSCAN de scikit-learn : **ARI = 1,000** et accord de 100 % sur le bruit "
  "dans les 6 configurations, avec les mêmes 5 313 points cœurs en 3D. Le résultat ne dépend pas de la taille des cellules ; "
  "seuls le nombre de cellules et le facteur de réplication changent. À cette échelle, en revanche, le distribué est "
  "**plusieurs centaines de fois plus lent**. Ce temps vient des frais fixes de Spark et de la sérialisation entre la JVM et "
  "Python, et non du calcul lui-même.")
CAPTURE(33, "Notebook 06, cellule 8.6 : tableau de validation et tableau croisé exact / distribué", "8.5")
ETAPE("8.6 Interprétation : cluster dense et atypiques")
FIGURE("fig29_dbscan_resultats.png", "Figure 29 — DBSCAN distribué : cluster dense et atypiques (notebook 06)")
b = db_prof.loc["Bruit (atypiques)"]
cp = db_prof.loc["Cluster principal"]
P(f"DBSCAN **ne segmente pas** la base : le cluster principal regroupe {fr(cp.part_clients_pct, 1)} % des clients. Les "
  "clients forment un continuum sans vallée de densité, et diminuer eps fragmente seulement la périphérie en micro-clusters "
  f"(problème des densités variables). En revanche, les **{fr(b.nb_clients)} clients classés bruit** "
  f"({fr(b.part_clients_pct, 1)} % de la base) pèsent **{fr(b.part_ca_pct, 1)} % du CA**. On y trouve deux familles : les "
  "**très gros comptes** (les 10 plus gros sont des Champions, dont 4 à l'export) et les **clients à forte annulation** "
  "(147 des 206 clients de S3). DBSCAN est donc un **détecteur d'atypiques**, complémentaire de K-Means.")
CAPTURE(34, "Notebook 06, cellule 8.7 : profils des groupes DBSCAN, croisement avec K-Means, top 10 des atypiques", "8.6")
ETAPE("8.7 Dépendances et limites")
PUCES([
    "**Dépendances** : PySpark ≥ 3.0 (`applyInPandas`, version testée 3.5.7), PyArrow, pandas, NumPy et **scikit-learn installé sur chaque worker**. Sur un cluster, il faut un environnement Python identique sur tous les nœuds (`spark.archives` ou image Docker). Le module est diffusé par `addPyFile`.",
    "**Mémoire par cellule** : toute une cellule étendue doit tenir dans un worker Python, et scikit-learn stocke les voisinages de tous les points.",
    "**Déséquilibre de charge** : avec des cellules de 4·eps, la cellule la plus chargée contient 1 976 points, contre une médiane de 11. Remède : un partitionnement adaptatif, par kd-tree ou fondé sur le coût.",
    "**Explosion avec la dimension** : chaque cellule a 3ᵈ − 1 voisines, et la réplication mesurée vaut ×3,3 en 3D contre ×2,3 en 2D (cellules de 4·eps). La méthode n'est viable qu'après une PCA à 2 ou 3 composantes.",
    "**Sensibilité à eps et densité unique**, héritées de DBSCAN. HDBSCAN répondrait au second point, mais il n'est pas distribué dans Spark.",
    "**Fusion sur le driver** : il n'y a ici que 64 clusters locaux. À grande échelle, il faudrait des composantes connexes distribuées (GraphFrames).",
])
P("**Bibliothèques existantes** (existence vérifiée en ligne, non testées ici) :")
PUCES([
    "**Apache Sedona** (projet Apache actif) propose `sedona.spark.stats.dbscan(dataframe, epsilon, min_pts, …)`. Il exige une **colonne géométrique** (points), GraphFrames et un répertoire de checkpoint. Il est conçu pour des données géospatiales.",
    "**alitouka/spark_dbscan** (Scala, package Spark) : distances euclidienne et de Manhattan uniquement, pas de mise à jour depuis plusieurs années.",
    "**irvingc/dbscan-on-spark** (Scala 2.10, version 0.2.0-SNAPSHOT à compiler soi-même ; fork `matfax` pour Spark 2.0) : non maintenu.",
])
SAUT()

# =============================================================================
# 9. COMPARAISON
# =============================================================================
T("9. Étape 9 — Comparaison des méthodes", 1)
ETAPE("9.1 Objectif")
P("Comparer K-Means sans PCA, K-Means avec PCA, DBSCAN exact et DBSCAN distribué sur des critères quantitatifs et "
  "qualitatifs justifiés, puis recommander une méthode.")
ETAPE("9.2 Code (extrait — notebook 07)")
CODE('''garde = labels >= 0                                  # pour DBSCAN : indices calculés hors bruit
silhouette_score(X8[garde], labels[garde])           # espace commun : 8 variables standardisées
davies_bouldin_score(X8[garde], labels[garde])
calinski_harabasz_score(X8[garde], labels[garde])
entropie = -(p * np.log(p)).sum() / np.log(k)        # équilibre des tailles (1 = tailles égales)''')
ETAPE("9.3 Justification des métriques")
TABLEAU(["Critère", "Ce qu'il mesure", "Sens", "Limites"], [
    ["Silhouette", "cohésion et séparation de chaque point : (b − a) / max(a, b)", "↑", "favorise les clusters convexes ; O(n²) ; indéfinie pour le bruit"],
    ["Davies-Bouldin", "pire rapport dispersions / distance entre centres", "↓", "fondé sur les centres, donc biaisé en faveur de K-Means"],
    ["Calinski-Harabasz", "variance inter / variance intra, corrigée des degrés de liberté", "↑", "dépend de n et de k ; favorise les clusters convexes"],
    ["Bruit, nb de clusters, équilibre", "exploitabilité métier", "—", "un déséquilibre peut être réel"],
    ["Temps, sensibilité, passage à l'échelle", "coût et robustesse", "—", "ici dominés par les frais fixes de Spark"],
], largeurs=[3.2, 5.6, 1, 6.6])
P("**Équité** : les indices sont calculés dans le **même espace** (les 8 variables standardisées). Pour DBSCAN, ils sont "
  "calculés **hors bruit**, ce qui le flatte puisque les points difficiles sont écartés : la part de bruit est donc toujours "
  "affichée à côté.")
ETAPE("9.4 Résultats")
TABLEAU(["Méthode", "Clusters", "Bruit", "Silhouette", "Davies-Bouldin", "Calinski-H.", "Entropie tailles", "Plus grand cluster", "Durée", "Sensibilité"],
        [[r.methode, r.nb_clusters, f"{fr(r.bruit_pct, 1)} %", fr(r.silhouette_8D, 3), fr(r.davies_bouldin_8D, 2),
          fr(r.calinski_harabasz_8D, 0), fr(r.entropie_tailles_normalisee, 2), f"{fr(r.plus_grand_cluster_pct, 1)} %",
          f"{fr(r.duree_mediane_s, 2)} s", r.sensibilite] for r in cmp_m.itertuples()],
        largeurs=[2.9, 1.2, 1.2, 1.5, 1.6, 1.6, 1.5, 1.6, 1.3, 2.8], taille=7.5, alignements=["g"] + ["d"] * 8 + ["g"])
FIGURE("fig30_comparaison_indices.png", "Figure 30 — Indices internes des quatre approches (notebook 07)")
FIGURE("fig31_comparaison_tailles.png", "Figure 31 — Répartition des clients entre clusters (notebook 07)")
CAPTURE(35, "Notebook 07, cellule 9.1 : tableau comparatif des quatre méthodes", "9.4")
ETAPE("9.5 Interprétation et méthode recommandée")
km_pca = cmp_m[cmp_m.methode == "K-Means avec PCA"].iloc[0]
km_sans = cmp_m[cmp_m.methode == "K-Means sans PCA"].iloc[0]
dbx = cmp_m[cmp_m.methode.str.startswith("DBSCAN exact")].iloc[0]
P(f"Dans l'espace commun, les deux K-Means sont équivalents : silhouette {fr(km_sans.silhouette_8D, 3)} sans PCA et "
  f"{fr(km_pca.silhouette_8D, 3)} avec PCA, Davies-Bouldin {fr(km_sans.davies_bouldin_8D, 2)} et {fr(km_pca.davies_bouldin_8D, 2)}. "
  f"La PCA n'améliore la séparation que dans son propre espace (silhouette {fr(km_pca.silhouette_espace_propre, 3)}). "
  "DBSCAN obtient de moins bons indices hors bruit, mais ils ne sont pas comparables tels quels : ils "
  f"portent sur un cluster qui contient {fr(dbx.plus_grand_cluster_pct, 1)} % des clients et quelques micro-clusters, avec une "
  f"entropie des tailles de {fr(dbx.entropie_tailles_normalisee, 2)} contre {fr(km_pca.entropie_tailles_normalisee, 2)} pour "
  "K-Means. **Méthode recommandée : K-Means avec PCA (k = 5)** pour segmenter, car il donne 5 segments équilibrés, nommables, "
  "stables (ARI ≈ 0,99) et passe à l'échelle nativement dans MLlib. **DBSCAN (distribué si nécessaire) est recommandé en "
  "complément**, comme filtre des comptes atypiques.")
SAUT()

# =============================================================================
# 10. PASSAGE À L'ÉCHELLE
# =============================================================================
T("10. Étape 10 — Passage à l'échelle", 1)
ETAPE("10.1 Objectif")
P("Mesurer l'évolution du temps de calcul de K-Means (Spark), du DBSCAN distribué et du DBSCAN exact (scikit-learn) quand le "
  "volume augmente : 25 %, 50 % et 100 % des clients, puis des données synthétiques répliquées ×5 et ×10 avec un léger bruit "
  "gaussien (écart-type 0,05). On étudie aussi l'effet du nombre de partitions et du cache, et on discute le cas d'un cluster "
  "réel avec 100 millions de clients.")
ETAPE("10.2 Code (extrait — notebook 07)")
CODE('''rep = base.crossJoin(spark.range(r).withColumnRenamed("id", "copie"))     # réplication x r
for i, c in enumerate(["CP1", "CP2", "CP3", "CP4"]):
    rep = rep.withColumn(c, F.col(c) + F.when(F.col("copie") == 0, 0.0)
                                        .otherwise(F.randn(SEED + i) * 0.05))  # léger bruit gaussien
df = assembleur.transform(rep).repartition(24).cache()
t_km = duree_mediane(lambda: KMeans(k=5, seed=SEED, featuresCol="features_pca").fit(df))''')
ETAPE("10.3 Résultats")
TABLEAU(["Volume", "Points", "K-Means Spark", "Itér.", "DBSCAN distribué", "DBSCAN exact", "Cellules", "Max pts/cellule", "Max / moyenne"],
        [[r.volume, fr(r.n_points), f"{fr(r.kmeans_spark_s, 2)} s", r.kmeans_iterations, f"{fr(r.dbscan_distribue_s, 1)} s",
          f"{fr(r.dbscan_exact_sklearn_s, 2)} s", fr(r.dbscan_nb_cellules), fr(r.dbscan_points_par_cellule_max),
          fr(r.dbscan_desequilibre_max_moy, 1)] for r in scal.itertuples()],
        largeurs=[1.5, 1.7, 2, 1.1, 2.3, 2, 1.6, 2.2, 1.9], taille=7.5, alignements=["g"] + ["d"] * 8)
FIGURE("fig32_scalabilite_temps.png", "Figure 32 — Temps d'exécution selon le volume et selon le nombre de partitions (notebook 07)")
FIGURE("fig33_scalabilite_desequilibre.png", "Figure 33 — Déséquilibre de charge du DBSCAN distribué (notebook 07)", 14)
CAPTURE(36, "Notebook 07, cellule 10.1 : tableau temps / volume", "10.3")
TABLEAU(["Partitions", "Durée K-Means (×10)"], [[r.partitions, f"{fr(r.kmeans_s, 2)} s"] for r in part.itertuples()],
        largeurs=[4, 4], alignements=["d", "d"])
TABLEAU(["Données", "Durée K-Means (×10)"], [[r.donnees, f"{fr(r.kmeans_s, 2)} s"] for r in cache.itertuples()],
        largeurs=[7, 4], alignements=["g", "d"])
CAPTURE(37, "Notebook 07, cellule 10.2 : tableaux partitions et cache", "10.3")
CAPTURE(38, "Spark UI (http://localhost:4040), onglet Stages, pendant le DBSCAN distribué sur les données ×10 : durée des tâches applyInPandas (déséquilibre)", "10.3")
ETAPE("10.4 Explication et interprétation")
s1, s10 = scal.iloc[2], scal.iloc[-1]
P(f"Entre 100 % et ×10 des données (de {fr(s1.n_points)} à {fr(s10.n_points)} points), la durée de K-Means passe de "
  f"{fr(s1.kmeans_spark_s, 2)} s à {fr(s10.kmeans_spark_s, 2)} s, celle du DBSCAN distribué de {fr(s1.dbscan_distribue_s, 1)} s "
  f"à {fr(s10.dbscan_distribue_s, 1)} s, et celle du DBSCAN exact de {fr(s1.dbscan_exact_sklearn_s, 2)} s à "
  f"{fr(s10.dbscan_exact_sklearn_s, 2)} s. Le déséquilibre entre cellules (rapport maximum / moyenne) atteint "
  f"{fr(s10.dbscan_desequilibre_max_moy, 1)} à ×10.")
par_iter = scal.kmeans_spark_s / scal.kmeans_iterations
pente = (math.log10(scal.dbscan_exact_sklearn_s.iloc[-1] / scal.dbscan_exact_sklearn_s.iloc[2])
         / math.log10(scal.n_points.iloc[-1] / scal.n_points.iloc[2]))
p_best = part.loc[part.kmeans_s.idxmin()]
p_200 = part[part.partitions == part.partitions.max()].iloc[0]
c_sans, c_avec = cache.kmeans_s.iloc[0], cache.kmeans_s.iloc[1]
PUCES([
    f"**K-Means** : O(n·k·d) par itération, naturellement parallèle (un *map* local, puis un *reduce* de k × d valeurs). Mesuré : la durée ne suit pas n mais le **nombre d'itérations**, avec environ {fr(par_iter.min(), 2)} à {fr(par_iter.max(), 2)} s par itération à tous les volumes. À cette échelle, chaque itération coûte surtout le lancement d'un job Spark, et le calcul des distances est négligeable.",
    f"**DBSCAN distribué** : un coût quasi constant (frais fixes d'une dizaine de jobs, UDF Python, `applyInPandas`). Mais la cellule la plus chargée grandit linéairement : elle contient {fr(s10.dbscan_points_par_cellule_max)} points à ×10, soit environ un tiers des points copiés. Une seule tâche traite donc une grande part des données (*straggler*). La réplication de la marge multiplie aussi le volume du *shuffle*.",
    f"**DBSCAN exact** : croissance plus rapide que n (pente d'environ {fr(pente, 1)} en échelle log-log entre 100 % et ×10), car la densité, donc le nombre de voisins, augmente. Par extrapolation, il rejoindrait le temps du distribué vers quelques centaines de milliers de points.",
    f"**Partitions** : sur {fr(s10.n_points)} points, le meilleur temps est obtenu avec {int(p_best.partitions)} partitions ({fr(p_best.kmeans_s, 1)} s). Avec {int(p_200.partitions)} partitions, il passe à {fr(p_200.kmeans_s, 1)} s, car le coût fixe des tâches domine quand elles contiennent peu de données. La règle « 2 à 4 partitions par cœur » ne vaut que pour des partitions volumineuses (environ 100 Mo).",
    f"**Cache** : {fr(c_sans, 1)} s sans cache contre {fr(c_avec, 1)} s avec cache ({fr(100 * (c_avec / c_sans - 1), 0)} %). Sans cache, K-Means recalcule toute la chaîne de transformations à chaque passage.",
    "**Effet de bord du protocole** : sur les données répliquées, DBSCAN trouve des dizaines de micro-clusters et aucun bruit, car les copies d'un même client forment des amas denses. Ces volumes ne servent qu'à mesurer le coût.",
])
P("**Avec 100 millions de clients sur un vrai cluster (YARN ou Kubernetes).**")
PUCES([
    "**Données** : les agrégations RFM sont des `groupBy` sur des milliards de transactions. Il faut un Parquet partitionné (par mois, par exemple), et prévoir `spark.sql.shuffle.partitions` en milliers.",
    "**K-Means** : il passe à l'échelle sans difficulté. Avec 100 M de points en 4D, soit 3,2 Go de valeurs brutes, les données mises en cache occupent de quelques Go à quelques dizaines de Go selon la représentation, répartis entre les exécuteurs, et chaque itération ne fait circuler que k × d valeurs. Les points à surveiller sont le nombre d'itérations, la mémoire des exécuteurs et l'initialisation k-means||, qui fait quelques passes supplémentaires.",
    "**PCA** : la matrice de covariance (d × d) se calcule en une passe distribuée, son coût est négligeable.",
    "**DBSCAN distribué** : c'est le point critique. Il faudrait un **partitionnement adaptatif** (kd-tree équilibré en nombre de points), car une grille uniforme placerait des millions de points dans les cellules du cœur dense. Il faudrait aussi une fusion par **composantes connexes distribuées** (GraphFrames), des workers Python avec scikit-learn sur chaque nœud, et éventuellement un **échantillonnage** pour régler eps.",
    "**Silhouette** : la silhouette exacte en O(n²) est impossible. On utilise la version Spark en O(n·k), ou un échantillon.",
    "**Réseau** : le *shuffle* traverse le réseau, alors qu'en local il est en mémoire. Les gains attendus viennent d'opérations sans *shuffle* et de jointures diffusées (`broadcast`).",
])
SAUT()

# =============================================================================
# 11. RECOMMANDATIONS
# =============================================================================
T("11. Étape 11 — Recommandations métier", 1)
ETAPE("11.1 Objectif")
P("Traduire chaque segment en action marketing concrète (offre, canal, fréquence), avec un objectif et un KPI de suivi, puis "
  "en déduire un plan d'action priorisé.")
ETAPE("11.2 Code (extrait — notebook 08)")
CODE('''d["en_retard"] = (d.Frequency >= 2) & (d.Recency > 1.5 * d.DelaiMoyenAchats)   # décrochage individuel
d["atypique_dbscan"] = d.dbscan == -1                                           # compte atypique''')
ETAPE("11.3 Résultats : leviers de ciblage")
TABLEAU(["Segment", "Nom", "Clients", "En retard", "CA en retard (£)", "Achat unique", "Atypiques", "CA atypiques (£)"],
        [[r.segment, r.nom, fr(r.nb_clients), fr(r.en_retard), fr(r.ca_en_retard), fr(r.achat_unique), fr(r.atypiques_dbscan),
          fr(r.ca_atypiques)] for r in leviers.itertuples()],
        largeurs=[1.4, 3.7, 1.5, 1.6, 2.4, 1.7, 1.6, 2.5], taille=8, alignements=["g", "g"] + ["d"] * 6)
CAPTURE(39, "Notebook 08, cellule 11.1 : tableau des leviers de ciblage", "11.3")
ETAPE("11.4 Recommandations par segment")
TABLEAU(["Segment", "Action", "Canal et fréquence", "Objectif", "KPI de suivi"],
        [[f"S{r.segment} — {r.nom}\n{fr(r.part_clients_pct, 1)} % clients · {fr(r.part_ca_pct, 1)} % CA", r.action,
          f"{r.canal} ; {r.frequence}", r.objectif, r.kpi] for r in reco.itertuples()],
        largeurs=[2.8, 5, 3.2, 2.7, 2.7], taille=7.5)
P("**Comptes atypiques (transversal)** : les clients classés comme bruit par DBSCAN sont confiés à un **chargé de comptes** et "
  "exclus des campagnes de masse.")
CAPTURE(40, "Notebook 08, cellule 11.2 : recommandations par segment", "11.4")
ETAPE("11.5 Plan d'action priorisé")
TABLEAU(["Priorité", "Action", "Cible", "Clients", "CA en jeu", "Horizon", "Coût"],
        [[r.priorite, r.action, r.cible, fr(r.nb_clients), f"{fr(r.ca_en_jeu / 1e3)} k£ ({fr(r.part_ca_total_pct, 1)} %)",
          r.horizon, r.cout] for r in plan.itertuples()],
        largeurs=[1.4, 4.6, 2.6, 1.5, 2.6, 2.4, 1.5], taille=8, alignements=["d", "g", "g", "d", "d", "g", "g"])
FIGURE("fig34_plan_action_priorise.png", "Figure 34 — Plan d'action priorisé (notebook 08)")
CAPTURE(41, "Notebook 08, cellule 11.3 : tableau du plan d'action", "11.5")
P("La priorité combine le **CA en jeu**, l'**urgence** et le **coût**. Les montants ne s'additionnent pas, car une partie des "
  "comptes atypiques sont aussi des Champions en retard. Chaque action est évaluée contre un **groupe témoin** d'environ 10 %.")
ETAPE("11.6 Pistes d'amélioration")
PUCES([
    "**Mise à jour périodique** : rescoring mensuel avec les modèles enregistrés, réentraînement trimestriel, suivi de l'ARI entre deux segmentations et d'une **matrice de migration** entre segments.",
    "**Enrichissement** : marge, catégories de produits, engagement e-mail, canal d'acquisition, indicateur B2B / B2C, Recency corrigée de la saisonnalité, meilleure identification des acheteurs (15 % du CA anonyme).",
    "**Évaluation causale** : tests A/B systématiques, puis modèles d'uplift.",
    "**Méthodes** : HDBSCAN (densités variables), mélange gaussien (GMM, disponible dans MLlib) pour une appartenance « souple ».",
])
SAUT()

# =============================================================================
# 12-14. SYNTHÈSES
# =============================================================================
T("12. Comparaison des méthodes — synthèse", 1)
TABLEAU(["Critère", "K-Means (avec PCA)", "DBSCAN (exact / distribué)"], [
    ["Nombre de groupes", "fixé (k = 5), choisi par coude, stabilité et métier", "automatique : 1 cluster dense, 3 micro-clusters, bruit"],
    ["Qualité interne", "silhouette modérée (continuum), segments équilibrés", "indices hors bruit non comparables ; un cluster à environ 94 %"],
    ["Robustesse", "ARI ≈ 0,99 entre graines", "très sensible à eps"],
    ["Atypiques", "dilués dans les segments", "isolés : 345 comptes, 27,7 % du CA"],
    ["Passage à l'échelle", "natif MLlib, O(n·k·d) par itération", "grille + applyInPandas : exact, mais déséquilibre et dimension"],
    ["Usage recommandé", "segmentation marketing", "détection des comptes atypiques"],
], largeurs=[3.6, 6.4, 6.4])
T("13. Limites et passage à l'échelle — synthèse", 1)
PUCES([
    "**Périmètre** : seuls les clients identifiés sont segmentés (environ 85 % du CA), sur deux ans d'historique et sans données de marge ni de canal.",
    "**Structure des données** : un continuum plutôt que des groupes séparés, donc des silhouettes modérées. Les segments sont des découpages utiles, pas des « espèces » naturelles.",
    "**Choix méthodologiques** : imputation du délai pour les clients à achat unique, winsorisation, k fixé à 5, eps fixé au genou. Chacun est justifié, mais influence le résultat.",
    "**Mesures de temps** : en mode local, elles sont dominées par les frais fixes de Spark et varient d'une exécution à l'autre ; elles ne préjugent pas d'un vrai cluster.",
    "**DBSCAN distribué** : exact, mais sensible au déséquilibre de charge et limité aux faibles dimensions. Il faudrait un partitionnement adaptatif et des composantes connexes distribuées à grande échelle.",
])
T("14. Recommandations — synthèse", 1)
NUM([
    "Relancer immédiatement les **213 Champions en retard** sur leur rythme (1,89 M£ de CA historique).",
    "Confier les **345 comptes atypiques** à un chargé de comptes (4,53 M£, 27,7 % du CA).",
    "Réactiver les **Réguliers à risque** avant la haute saison (août-septembre).",
    "Automatiser le **parcours d'accueil** des nouveaux clients (508 clients à achat unique dans S4).",
    "Diagnostiquer les causes d'annulation du segment **Retours fréquents**.",
    "Une seule campagne de réactivation à bas coût pour les **Clients perdus**, puis arrêt des sollicitations.",
])
SAUT()

# =============================================================================
# 15. CONCLUSION
# =============================================================================
T("15. Conclusion et perspectives", 1)
P("Ce projet a construit, de bout en bout et sur Spark, une segmentation des clients d'un e-commerce de cadeaux. Le travail sur "
  "les données a été déterminant : il a permis de détecter un doublon caché lors de la fusion des feuilles, de traiter les "
  "annulations par un appariement exact, et de construire des variables justifiées par le cas métier. Ces variables ont été "
  "transformées (log1p) et normalisées (StandardScaler), et la PCA a révélé une redondance à trois variables invisible autrement.")
P("K-Means avec PCA, k = 5, fournit **cinq segments stables et actionnables** : Champions, Réguliers à risque, Clients à "
  "retours fréquents, Nouveaux clients et Clients perdus. 22,8 % des clients réalisent 76,9 % du CA. DBSCAN, rendu distribué "
  "par une grille avec marge et une fusion Union-Find, **reproduit exactement** le DBSCAN de référence. Il montre que la base "
  "est un continuum de densité, et isole 345 comptes atypiques qui pèsent 27,7 % du CA. Les deux méthodes sont donc "
  "complémentaires.")
P("**Perspectives** : enrichir les données (marge, catégories, engagement), corriger la Recency de la saisonnalité, mesurer "
  "l'effet des actions par tests A/B, industrialiser le rescoring mensuel, et, à grande échelle, remplacer la grille uniforme "
  "du DBSCAN par un partitionnement adaptatif.")
SAUT()

# =============================================================================
# ANNEXES
# =============================================================================
T("Annexes", 1)
T("A. Reproduction des résultats", 2)
CODE('''# Windows (PowerShell), depuis la racine du projet
.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
.\\.venv\\Scripts\\python.exe src\\conversion_donnees.py          # Excel -> CSV -> Parquet
# puis exécuter les notebooks dans l'ordre : 00, 01, ..., 08 (noyau « Python 3.11 (Projet 6 Spark) »)
.\\.venv\\Scripts\\python.exe src\\schemas.py                     # figures 0 et 1
.\\.venv\\Scripts\\python.exe rapport\\generer_rapport.py          # ce rapport''')
T("B. Arborescence et livrables", 2)
TABLEAU(["Livrable", "Emplacement"], [
    ["Jeu de données et description des variables", "data/raw/, data/processed/, docs/dictionnaire_variables.md"],
    ["Notebook de feature engineering", "notebooks/03_feature_engineering.ipynb, src/features.py"],
    ["Code des expérimentations de clustering", "notebooks/04 à 07, src/dbscan_distribue.py"],
    ["Visualisations et analyse des segments", "figures/fig00 à fig36, notebooks/08"],
    ["Comparaison des méthodes", "notebooks/07, outputs/comparaison_01_methodes.csv"],
    ["Documentation et présentation", "README.md, rapport/rapport_TP.docx, presentation/presentation.pptx"],
], largeurs=[6.4, 10])
T("C. Liste des captures d'écran à réaliser", 2)
TABLEAU(["N°", "Quoi capturer", "Section"], [[n, q, o] for n, q, o in sorted(CAPTURES)], largeurs=[1.2, 12.6, 2.6], taille=8)
T("D. Références", 2)
PUCES([
    "Bahmani B., Moseley B., Vattani A., Kumar R., Vassilvitskii S. (2012). Scalable K-Means++. *Proceedings of the VLDB Endowment*, 5(7).",
    "Ben-Hur A., Elisseeff A., Guyon I. (2002). A stability based method for discovering structure in clustered data. *Pacific Symposium on Biocomputing*.",
    "Caliński T., Harabasz J. (1974). A dendrite method for cluster analysis. *Communications in Statistics*, 3(1).",
    "Chen D., Sain S. L., Guo K. (2012). Data mining for the online retail industry: a case study of RFM model-based customer segmentation using data mining. *Journal of Database Marketing & Customer Strategy Management*, 19(3).",
    "Chen D. (2019). Online Retail II [jeu de données]. UCI Machine Learning Repository.",
    "Davies D. L., Bouldin D. W. (1979). A cluster separation measure. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 1(2).",
    "Ester M., Kriegel H.-P., Sander J., Xu X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. *KDD-96*.",
    "He Y., Tan H., Luo W., et al. (2011). MR-DBSCAN: an efficient parallel density-based clustering algorithm using MapReduce. *IEEE ICPADS*.",
    "Hubert L., Arabie P. (1985). Comparing partitions. *Journal of Classification*, 2(1).",
    "Jolliffe I. T. (2002). *Principal Component Analysis*, 2ᵉ éd. Springer.",
    "Kaufman L., Rousseeuw P. J. (1990). *Finding Groups in Data*. Wiley.",
    "Rousseeuw P. J. (1987). Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics*, 20.",
    "Sander J., Ester M., Kriegel H.-P., Xu X. (1998). Density-based clustering in spatial databases: the algorithm GDBSCAN and its applications. *Data Mining and Knowledge Discovery*, 2(2).",
])

sortie = RACINE / "rapport" / "rapport_TP.docx"
doc.save(sortie)
print("Rapport écrit :", sortie, "—", len(CAPTURES), "captures référencées")

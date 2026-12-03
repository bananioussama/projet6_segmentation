"""
generer_presentation_technique.py — Version technique détaillée (18 diapositives) : presentation/presentation_technique.pptx.
Les chiffres sont lus dans outputs/ (résultats des notebooks) ; les figures dans figures/.
Exécution : python presentation/generer_presentation.py
"""

from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

RACINE = Path(__file__).resolve().parents[1]
FIG, OUT = RACINE / "figures", RACINE / "outputs"

NAVY = RGBColor(0x1B, 0x2A, 0x41)
BLEU = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
VERT = RGBColor(0x00, 0x8A, 0x17)
GRIS = RGBColor(0x59, 0x59, 0x59)
GRIS_CLAIR = RGBColor(0xF3, 0xF6, 0xFA)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
NOIR = RGBColor(0x19, 0x19, 0x19)
SEGMENTS = [RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x00, 0xB8, 0x94),
            RGBColor(0xF2, 0xA6, 0x00), RGBColor(0xEE, 0x7F, 0xAC)]
TITRE_POLICE, CORPS_POLICE = "Cambria", "Calibri"


def fr(x, d=0):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def lire(nom):
    return pd.read_csv(OUT / nom, encoding="utf-8-sig")


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VIDE = prs.slide_layouts[6]
NUM = {"n": 0}


def nouvelle(fond=None):
    s = prs.slides.add_slide(VIDE)
    NUM["n"] += 1
    if fond is not None:
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = fond
    return s


def texte(s, x, y, w, h, contenu, taille=16, couleur=NOIR, gras=False, police=CORPS_POLICE, align=PP_ALIGN.LEFT,
          ancre=MSO_ANCHOR.TOP, italique=False):
    """contenu : str ou liste de str (un paragraphe par élément) ; préfixe '• ' => puce."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancre
    tf.margin_left = tf.margin_right = Inches(0.05)
    lignes = contenu if isinstance(contenu, list) else [contenu]
    for i, l in enumerate(lignes):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        puce = l.startswith("• ")
        r = p.add_run()
        r.text = ("•  " + l[2:]) if puce else l
        r.font.size, r.font.bold, r.font.name, r.font.italic = Pt(taille), gras, police, italique
        r.font.color.rgb = couleur
        p.space_after = Pt(6)
    return tb


def titre(s, t, sombre=False):
    texte(s, 0.6, 0.35, 12.1, 0.9, t, taille=32, couleur=BLANC if sombre else NAVY, gras=True, police=TITRE_POLICE)
    if not sombre:
        texte(s, 12.2, 7.0, 0.9, 0.35, str(NUM["n"]), taille=11, couleur=GRIS, align=PP_ALIGN.RIGHT)


def image(s, nom, x, y, w, h):
    """Insère une figure en la faisant tenir dans la boîte (w, h), centrée, sans déformation."""
    with Image.open(FIG / nom) as im:
        ratio = im.width / im.height
    if w / h > ratio:
        lw, lh = h * ratio, h
    else:
        lw, lh = w, w / ratio
    s.shapes.add_picture(str(FIG / nom), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2), Inches(lw), Inches(lh))


def carte(s, x, y, w, h, valeur, libelle, couleur=BLEU, fond=GRIS_CLAIR, taille_valeur=30, couleur_libelle=NOIR):
    forme = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    forme.adjustments[0] = 0.08
    forme.fill.solid()
    forme.fill.fore_color.rgb = fond
    forme.line.fill.background()
    forme.shadow.inherit = False
    texte(s, x + 0.2, y + 0.12, w - 0.4, h * 0.48, valeur, taille=taille_valeur, couleur=couleur, gras=True,
          police=TITRE_POLICE, ancre=MSO_ANCHOR.BOTTOM)
    texte(s, x + 0.2, y + h * 0.52, w - 0.4, h * 0.46, libelle, taille=13, couleur=couleur_libelle)


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t


def tableau(s, x, y, w, entetes, lignes, largeurs, taille=12, hauteur_ligne=0.42):
    forme = s.shapes.add_table(len(lignes) + 1, len(entetes), Inches(x), Inches(y), Inches(w),
                               Inches(hauteur_ligne * (len(lignes) + 1)))
    t = forme.table
    for j, l in enumerate(largeurs):
        t.columns[j].width = Inches(l)
    for j, e in enumerate(entetes):
        c = t.cell(0, j)
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY
        c.text_frame.text = ""
        r = c.text_frame.paragraphs[0].add_run()
        r.text, r.font.size, r.font.bold, r.font.color.rgb, r.font.name = e, Pt(taille), True, BLANC, CORPS_POLICE
    for i, ligne in enumerate(lignes, start=1):
        for j, v in enumerate(ligne):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = GRIS_CLAIR if i % 2 else BLANC
            c.text_frame.text = ""
            c.text_frame.word_wrap = True
            r = c.text_frame.paragraphs[0].add_run()
            r.text, r.font.size, r.font.name, r.font.color.rgb = str(v), Pt(taille), CORPS_POLICE, NOIR
    return t


# ----------------------------------------------------------------------------- données
bilan = lire("nettoyage_01_avant_apres.csv")
pca_var = lire("pca_01_variance_expliquee.csv")
stab = lire("kmeans_02_stabilite_ari.csv")
grille = lire("kmeans_01_grille_k.csv")
syn = lire("segments_06_synthese_noms.csv").set_index("segment")
med = lire("segments_01_profils_medians.csv").set_index("segment")
dbp = lire("dbscan_03_profils_groupes.csv").set_index("groupe")
dbv = lire("dbscan_02_validation_exact_vs_distribue.csv")
cmp_m = lire("comparaison_01_methodes.csv")
scal = lire("scalabilite_01_temps_volume.csv")
plan = lire("recommandations_03_plan_action.csv")
reco = lire("recommandations_02_par_segment.csv")
ari = stab[stab.espace.str.startswith("avec PCA")].set_index("k").ari_moyen
sil = grille[grille.espace.str.startswith("avec PCA")].set_index("k").silhouette_euclidienne
bruit = dbp.loc["Bruit (atypiques)"]

# ============================================================================= 1. Titre
s = nouvelle(NAVY)
s.shapes.add_picture(str(RACINE / "presentation" / "assets" / "logo_emsi_blanc.png"), Inches(0.8), Inches(0.35),
                     height=Inches(0.95))
texte(s, 0.8, 1.55, 11.7, 0.6, "Module Big Data — Projet 6 — 2026-2027", taille=18, couleur=RGBColor(0xCA, 0xDC, 0xFC))
texte(s, 0.8, 2.1, 11.7, 1.7, "Segmentation des clients par Machine Learning non supervisé", taille=40, couleur=BLANC,
      gras=True, police=TITRE_POLICE)
texte(s, 0.8, 3.85, 11.7, 0.6, "Spark MLlib · K-Means · DBSCAN distribué · PCA · Online Retail II", taille=20,
      couleur=RGBColor(0xCA, 0xDC, 0xFC), italique=True)
texte(s, 0.8, 4.9, 11.7, 0.45, "Réalisé par", taille=15, couleur=RGBColor(0xF4, 0x72, 0x30), gras=True)
texte(s, 0.8, 5.35, 11.7, 1.0, ["BANANI Oussama · ESSIFI Aymene", "LANOUARI Mouna · ZIDANI Rihab"], taille=18,
      couleur=BLANC, gras=True)
notes(s, "Bonjour. Nous allons vous présenter le projet 6 : la segmentation des clients d'un site e-commerce britannique "
         "à partir de leurs comportements d'achat, sans aucune catégorie connue à l'avance. Tout le traitement est "
         "réalisé avec Apache Spark : préparation des données, construction des variables, PCA, K-Means de MLlib, "
         "ainsi qu'un DBSCAN que nous avons rendu distribué nous-mêmes. L'objectif final n'est pas un modèle, mais "
         "des recommandations concrètes pour l'équipe marketing.")

# ============================================================================= 2. Cas métier
s = nouvelle()
titre(s, "Un cas métier qui guide chaque choix technique")
image(s, "fig01_cas_metier.png", 0.6, 1.35, 12.1, 5.55)
notes(s, "Le point de départ est un problème métier. L'entreprise envoie aujourd'hui les mêmes campagnes à tous ses "
         "clients. Objectif : augmenter la valeur client sur 12 mois à budget constant, avec trois leviers : "
         "fidélisation, réactivation et montée en gamme, plus l'accueil des nouveaux clients et le suivi des comptes "
         "atypiques. De là découlent sept questions métier, et chaque variable construite répond à au moins l'une "
         "d'elles. L'équipe marketing veut 4 à 6 segments interprétables et stables ; ce sera la contrainte du choix "
         "de k. Les KPIs se mesurent contre un groupe témoin.")

# ============================================================================= 3. Données
s = nouvelle()
titre(s, "Online Retail II : deux ans de transactions réelles")
for i, (v, l, c) in enumerate([("1 067 371", "lignes de factures (2 feuilles Excel)", BLEU),
                               ("5 942", "clients identifiés · 43 pays", BLEU),
                               ("22,5 %", "des lignes sans Customer ID (15 % du CA)", ORANGE),
                               ("× 3", "entre le creux de février et le pic de novembre", ORANGE)]):
    carte(s, 0.6, 1.4 + i * 1.38, 3.9, 1.22, v, l, couleur=c)
image(s, "fig06_ca_mensuel.png", 4.8, 1.35, 8.0, 5.6)
notes(s, "Le jeu Online Retail II de l'UCI contient environ un million de lignes, de décembre 2009 à décembre 2011, "
         "réparties sur deux feuilles Excel. Spark ne lit pas Excel : on passe par un CSV, puis par du Parquet, sept "
         "fois plus compact. L'exploration a révélé trois choses : 22,5 % des lignes n'ont pas d'identifiant client, "
         "les annulations concernent 43 % des clients, et l'activité est très saisonnière, avec un pic en novembre "
         "avant Noël. Cette saisonnalité influencera la lecture de la Recency.")

# ============================================================================= 4. Pipeline
s = nouvelle()
titre(s, "Un pipeline Spark de bout en bout")
image(s, "fig00_pipeline_global.png", 0.5, 1.4, 12.3, 5.5)
notes(s, "Voici le pipeline global. Les données brutes sont fusionnées et nettoyées, puis agrégées en une ligne par "
         "client avec un groupBy. Les variables sont transformées et standardisées dans un Pipeline Spark ML, puis "
         "réduites par PCA. Deux familles de clustering sont comparées : K-Means de MLlib, et DBSCAN, en version exacte "
         "et en version distribuée. On évalue ensuite la qualité, la stabilité et le passage à l'échelle, avant de "
         "traduire les segments en plan d'action. Chaque étape correspond à un notebook exécutable de haut en bas.")

# ============================================================================= 5. Nettoyage
s = nouvelle()
titre(s, "Nettoyage : six règles mesurées, une anomalie cachée")
image(s, "fig08_bilan_nettoyage.png", 0.5, 1.35, 8.3, 4.2)
carte(s, 9.1, 1.4, 3.7, 1.55, "22 523", "lignes en double : les deux feuilles se chevauchent du 1er au 9/12/2010", ORANGE)
carte(s, 9.1, 3.1, 3.7, 1.55, "77 %", "du montant annulé neutralisé par appariement exact vente / annulation", BLEU)
carte(s, 9.1, 4.8, 3.7, 1.55, "794 183", "lignes propres · 5 839 clients à segmenter", VERT)
texte(s, 0.7, 5.75, 8.0, 1.2, ["• Suppression : client manquant, codes de service (POST, M…), prix ≤ 0, doublons exacts",
                               "• Conservées : les grosses commandes réelles, qui signent les grossistes"], taille=15)
notes(s, "Chaque règle de nettoyage est justifiée et mesurée. La découverte importante est un doublon caché : les "
         "deux feuilles Excel se chevauchent sur neuf jours, et une fusion naïve aurait compté ces ventes deux fois. "
         "Pour les annulations, on ne s'est pas contenté de les supprimer : on apparie chaque annulation à la vente "
         "qu'elle compense. Sinon, un client ayant commandé puis annulé 80 995 articles serait passé pour un énorme "
         "acheteur. Les valeurs extrêmes réelles sont gardées : ce sont les grossistes, une cible métier.")

# ============================================================================= 6. Feature engineering
s = nouvelle()
titre(s, "Dix variables construites, huit retenues")
tableau(s, 0.6, 1.4, 6.6, ["Variable", "Question métier", "Transformation"], [
    ["Recency (jours)", "Q2 qui part ? Q3 qui arrive ?", "aucune"],
    ["Frequency (factures)", "Q1, Q3, Q4", "log1p"],
    ["Monetary (CA net, £)", "Q1 qui fait le CA ?", "log1p"],
    ["Panier moyen (£)", "Q4 montée en gamme, Q5", "log1p"],
    ["Nb produits distincts", "Q4 ventes croisées", "log1p"],
    ["Ancienneté (jours)", "Q3 nouveaux clients", "aucune"],
    ["Délai entre achats (j)", "Q7 rythme d'achat", "log1p"],
    ["Taux d'annulation", "Q5 atypiques", "winsorisation p99"],
], [2.3, 2.6, 1.7], taille=12)
texte(s, 0.6, 5.4, 6.6, 1.5, ["• Écartées : QuantitéTotale (ρ = 0,95 avec Monetary), NbPays (quasi constant)",
                              "• Pays : variable illustrative, pour le profilage seulement"], taille=14)
image(s, "fig11_correlations_spearman.png", 7.5, 1.3, 5.3, 5.7)
notes(s, "Les transactions sont agrégées par client avec un groupBy sur le Customer ID. La date de référence est le "
         "lendemain de la dernière transaction. On construit dix variables, chacune reliée à une question métier. La "
         "matrice de Spearman, robuste aux valeurs extrêmes, montre une seule redondance forte : la quantité totale et "
         "le CA, à 0,95. On garde le CA, en livres sterling. Les grandeurs monétaires suivent une loi log-normale, "
         "d'où le log1p ; le taux d'annulation, borné, est winsorisé au 99e centile.")

# ============================================================================= 7. Normalisation
s = nouvelle()
titre(s, "Normalisation : donner à chaque variable le même poids")
image(s, "fig13_normalisation.png", 0.5, 1.35, 12.3, 4.4)
carte(s, 0.6, 5.85, 3.9, 1.3, "× 67 000", "poids de la Recency dans la distance sans normalisation", ORANGE, taille_valeur=26)
carte(s, 4.75, 5.85, 3.9, 1.3, "× 13", "écart de variance entre variables avec MinMaxScaler", ORANGE, taille_valeur=26)
carte(s, 8.9, 5.85, 3.9, 1.3, "μ = 0, σ = 1", "StandardScaler (withMean) : prérequis de la PCA", BLEU, taille_valeur=26)
notes(s, "K-Means et DBSCAN reposent sur la distance euclidienne. Sans normalisation, la Recency, exprimée en jours, "
         "pèserait environ 67 000 fois plus que la fréquence. Pourquoi StandardScaler plutôt que MinMaxScaler ? "
         "MinMax dépend des deux clients les plus extrêmes : les variances obtenues varient d'un facteur 13, donc les "
         "variables ne pèsent pas autant. StandardScaler donne une variance de 1 à chacune, et son centrage est "
         "indispensable car la PCA de Spark ne recentre pas les données.")

# ============================================================================= 8. PCA
s = nouvelle()
titre(s, "PCA : 4 composantes, 88,5 % de l'information")
image(s, "fig17_pca_projection_clients.png", 0.5, 1.35, 8.6, 4.4)
carte(s, 9.4, 1.4, 3.4, 1.5, f"k = 4", f"{fr(pca_var.variance_cumulee_pct.iloc[3], 1)} % de variance ; panier et annulation représentés à 98-99 %", BLEU)
carte(s, 9.4, 3.05, 3.4, 1.5, "cos = 0,996", "CP8 = redondance log M − log F − log P isolée", BLEU)
carte(s, 9.4, 4.7, 3.4, 1.5, "17,8 → 108", "contraste des distances de 8D à 2D", ORANGE)
texte(s, 0.7, 5.9, 8.3, 1.1, ["• CP1 = valeur et intensité · CP2 = cycle de vie · CP3-CP4 = annulations et panier",
                              "• Un continuum de clients, pas des îlots séparés"], taille=15)
notes(s, "La PCA garde 4 composantes, soit 88,5 % de la variance. Le critère de Kaiser n'en aurait gardé que 3, mais "
         "le panier et le taux d'annulation auraient été mal représentés. Elle a révélé une redondance invisible dans "
         "la matrice de corrélation : par construction, Panier égale CA sur Fréquence. La 8e composante capte "
         "exactement cette relation, avec un cosinus de 0,996. La réduction de dimension rend aussi les voisinages "
         "beaucoup plus nets, ce qui est essentiel pour DBSCAN. Limite : les axes ne sont plus interprétables "
         "directement.")

# ============================================================================= 9. Choix de k
s = nouvelle()
titre(s, "Choix de k : la stabilité tranche")
image(s, "fig19_kmeans_silhouette.png", 0.5, 1.35, 8.6, 3.6)
carte(s, 9.4, 1.4, 3.4, 1.65, f"k = 4", f"silhouette max ({fr(sil[4], 3)}) mais ARI entre graines = {fr(ari[4], 2)} : instable", ORANGE)
carte(s, 9.4, 3.2, 3.4, 1.65, f"k = 5", f"ARI = {fr(ari[5], 3)} · coude · 4 à 6 segments", VERT)
texte(s, 0.7, 5.15, 8.4, 1.8, ["• Coude : au-delà de k = 5, le gain d'inertie est divisé par deux",
                               "• Silhouette maximale à k = 4, mais deux optima locaux selon la graine",
                               "• Choix : k = 5, la partition la plus reproductible (10 graines, 45 paires)"], taille=15)
notes(s, "Pour choisir k, nous avons croisé trois critères. Le coude indique 5. La silhouette est maximale à 4. Mais en "
         "relançant K-Means avec dix graines différentes, k = 4 donne deux partitions très différentes selon "
         "l'initialisation : l'ARI moyen est de 0,80 seulement. k = 5 converge vers la même partition dans tous les "
         "cas, avec un ARI de 0,99. Pour le marketing, c'est décisif : un client ne doit pas changer de segment à "
         "chaque recalcul. Nous avons accepté une silhouette un peu plus basse en échange de la reproductibilité.")

# ============================================================================= 10. Segments
s = nouvelle()
titre(s, "Cinq segments K-Means dans l'espace PCA")
image(s, "fig21_kmeans_segments_pca.png", 0.4, 1.35, 12.5, 4.6)
texte(s, 0.7, 6.1, 12.0, 1.0, ["• Avec ou sans PCA : même partition à 91 % (ARI = 0,912), même qualité dans l'espace complet ; PCA retenue (sans redondance)",
                               "• Le segment 3 n'apparaît que dans le plan CP3 × CP4 : la 4ᵉ composante était nécessaire"], taille=15)
notes(s, "Voici les cinq segments, dans les deux plans factoriels. Le K-Means avec PCA et le K-Means sans PCA donnent "
         "presque la même partition, et dans l'espace complet leur qualité est identique. Nous retenons la version "
         "PCA parce qu'elle élimine la redondance, converge en moins d'itérations et travaille dans le même espace "
         "que DBSCAN. Les segments découpent un continuum : la silhouette euclidienne reste modérée, "
         "autour de 0,3. Notez le petit segment vert : invisible dans le premier plan, il apparaît nettement dans le "
         "plan des annulations, ce qui justifie a posteriori la quatrième composante.")

# ============================================================================= 11. Profils
s = nouvelle()
titre(s, "Profils et noms des segments")
largeur = 2.36
for i, (seg, r) in enumerate(syn.iterrows()):
    x = 0.6 + i * (largeur + 0.13)
    m = med.loc[seg]
    forme = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.45), Inches(largeur), Inches(5.5))
    forme.adjustments[0] = 0.05
    forme.fill.solid()
    forme.fill.fore_color.rgb = GRIS_CLAIR
    forme.line.color.rgb = SEGMENTS[i]
    forme.line.width = Pt(2.5)
    texte(s, x + 0.15, 1.6, largeur - 0.3, 0.9, f"S{seg} — {r.nom}", taille=17, couleur=SEGMENTS[i], gras=True, police=TITRE_POLICE)
    texte(s, x + 0.15, 2.65, largeur - 0.3, 0.75, f"{fr(r.part_ca_pct, 1)} %", taille=34, couleur=NAVY, gras=True, police=TITRE_POLICE)
    texte(s, x + 0.15, 3.35, largeur - 0.3, 0.4, "du CA net", taille=13, couleur=GRIS)
    texte(s, x + 0.15, 3.85, largeur - 0.3, 3.0, [
        f"{fr(r.part_clients_pct, 1)} % des clients",
        f"Recency : {fr(m.Recency)} j",
        f"{fr(m.Frequency)} facture{'s' if m.Frequency > 1 else ''}",
        f"CA médian : {fr(m.Monetary)} £",
        f"Taux d'annulation : {fr(100 * m.TauxAnnulation)} %"], taille=13)
notes(s, "Les segments sont décrits avec les variables d'origine. Les Champions : 23 % des clients mais 77 % du CA, "
         "avec un achat récent et douze factures. Les Réguliers à risque : un profil moyen, mais leur dernier achat "
         "est plus ancien que leur rythme habituel, et ils ont manqué la haute saison. Les Clients à retours "
         "fréquents : 3,5 % des clients, avec un taux d'annulation médian de 21 %. Les Nouveaux clients, arrivés pendant "
         "la saison 2011. Et les Clients perdus, partis depuis plus d'un an. Quatre des hypothèses du cas métier sont "
         "confirmées.")

# ============================================================================= 12. DBSCAN principe
s = nouvelle()
titre(s, "DBSCAN distribué : grille, marge eps, fusion")
image(s, "fig28_schema_dbscan_distribue.png", 0.4, 1.3, 12.5, 4.9)
texte(s, 0.7, 6.3, 12.0, 0.8, "Absent de MLlib : les voisinages traversent les partitions et les clusters doivent être fusionnés",
      taille=15, italique=True, couleur=GRIS)
notes(s, "DBSCAN regroupe les points denses et marque les autres comme bruit. Il n'est pas dans MLlib, parce qu'il a "
         "besoin des voisins de chaque point, où qu'ils soient, et que ses clusters traversent les partitions. Notre "
         "approche, inspirée de MR-DBSCAN : une grille spatiale ; chaque point est copié dans les cellules voisines "
         "situées à moins de eps ; un DBSCAN scikit-learn s'exécute dans chaque cellule via applyInPandas ; enfin, on "
         "fusionne les clusters locaux qui partagent un point cœur, avec un Union-Find. eps est choisi au genou de la "
         "courbe des k-distances, et minPts vaut deux fois la dimension.")

# ============================================================================= 13. Résultats DBSCAN
s = nouvelle()
titre(s, "DBSCAN : exact une fois distribué, révélateur d'atypiques")
image(s, "fig29_dbscan_resultats.png", 0.4, 1.35, 8.9, 3.9)
carte(s, 9.55, 1.4, 3.25, 1.6, "ARI = 1,000", "distribué = exact, dans 6 configurations", VERT)
carte(s, 9.55, 3.15, 3.25, 1.6, f"{fr(bruit.nb_clients)}", f"comptes atypiques = {fr(bruit.part_ca_pct, 1)} % du CA", ORANGE)
carte(s, 9.55, 4.9, 3.25, 1.6, f"{fr(dbp.loc['Cluster principal', 'part_clients_pct'], 1)} %", "des clients dans un seul cluster dense", BLEU)
texte(s, 0.7, 5.5, 8.6, 1.5, ["• Pas de segmentation : la base est un continuum de densité",
                              "• Mais un filtre précieux : grossistes à l'export et clients à forte annulation"], taille=15)
notes(s, "Le DBSCAN distribué reproduit exactement le DBSCAN de scikit-learn : un ARI de 1 et les mêmes points cœurs, "
         "quelle que soit la taille des cellules. En revanche, à cette échelle il est des centaines de fois plus lent, "
         "à cause des frais fixes de Spark. Sur le fond, DBSCAN ne segmente pas : un seul cluster dense regroupe 94 % "
         "des clients. Mais les 345 points de bruit pèsent 28 % du CA : ce sont les plus gros grossistes et les clients "
         "qui annulent beaucoup. DBSCAN est donc un excellent détecteur de comptes atypiques.")

# ============================================================================= 14. Comparaison
s = nouvelle()
titre(s, "Comparaison des méthodes")
tableau(s, 0.6, 1.4, 12.1, ["Méthode", "Clusters", "Bruit", "Silhouette (8D)", "Davies-Bouldin", "Calinski-H.", "Équilibre", "Durée"],
        [[r.methode, r.nb_clusters, f"{fr(r.bruit_pct, 1)} %", fr(r.silhouette_8D, 3), fr(r.davies_bouldin_8D, 2),
          fr(r.calinski_harabasz_8D), fr(r.entropie_tailles_normalisee, 2), f"{fr(r.duree_mediane_s, 2)} s"]
         for r in cmp_m.itertuples()],
        [3.3, 1.1, 1.1, 1.6, 1.6, 1.4, 1.2, 0.8], taille=13, hauteur_ligne=0.55)
carte(s, 0.6, 4.55, 5.9, 1.6, "Segmenter", "K-Means + PCA (k = 5) : équilibré, stable, nommable, natif MLlib", BLEU, taille_valeur=26)
carte(s, 6.8, 4.55, 5.9, 1.6, "Détecter", "DBSCAN : comptes atypiques ; distribué si le volume l'exige", ORANGE, taille_valeur=26)
texte(s, 0.6, 6.35, 12.1, 0.7, "Indices calculés dans un espace commun (8 variables standardisées) ; DBSCAN hors bruit.",
      taille=13, italique=True, couleur=GRIS)
notes(s, "Pour comparer équitablement, tous les indices sont calculés dans le même espace, celui des huit variables "
         "standardisées, et hors bruit pour DBSCAN. La silhouette mesure la cohésion et la séparation, Davies-Bouldin "
         "le rapport des dispersions aux distances entre centres, Calinski-Harabasz le rapport des variances inter et "
         "intra. L'équilibre des tailles montre la différence de fond : K-Means produit cinq groupes utilisables, "
         "DBSCAN un groupe géant. Recommandation : K-Means avec PCA pour segmenter, DBSCAN pour détecter les comptes "
         "atypiques.")

# ============================================================================= 15. Passage à l'échelle
s = nouvelle()
titre(s, "Passage à l'échelle")
image(s, "fig32_scalabilite_temps.png", 0.4, 1.35, 8.9, 3.9)
s10 = scal.iloc[-1]
par_iter = scal.kmeans_spark_s / scal.kmeans_iterations
part = lire("scalabilite_02_partitions.csv")
carte(s, 9.55, 1.4, 3.25, 1.6, f"{fr(par_iter.min(), 2)}-{fr(par_iter.max(), 2)} s",
      f"par itération de K-Means, de {fr(scal.n_points.min())} à {fr(s10.n_points)} points", VERT, taille_valeur=26)
carte(s, 9.55, 3.15, 3.25, 1.6, f"⅓ des points", f"dans la cellule DBSCAN la plus chargée ({fr(s10.dbscan_points_par_cellule_max)})",
      ORANGE, taille_valeur=26)
carte(s, 9.55, 4.9, 3.25, 1.6, f"× {fr(part.kmeans_s.max() / part.kmeans_s.min(), 0)}",
      "plus lent avec 200 partitions qu'avec 6 (58 320 points)", ORANGE, taille_valeur=26)
texte(s, 0.7, 5.5, 8.6, 1.5, ["• 100 M de clients : K-Means passe à l'échelle nativement (un reduce de k × d valeurs)",
                              "• DBSCAN : partitionnement adaptatif et composantes connexes distribuées nécessaires"], taille=15)
notes(s, "Nous avons mesuré les temps sur 25, 50 et 100 % des clients, puis sur des données répliquées cinq et dix "
         "fois avec un léger bruit. À cette échelle, le temps de K-Means ne dépend pas du volume mais du nombre "
         "d'itérations : environ 0,14 à 0,24 seconde par itération, ce qui correspond au lancement d'un job Spark. Le "
         "DBSCAN distribué a un coût fixe d'environ 50 secondes, mais sa cellule la plus dense contient un tiers des "
         "points : la parallélisation réelle est faible. Trop de partitions coûte cher sur de petites données : 200 "
         "partitions sont 30 fois plus lentes que 6. Le cache fait gagner 21 %. Avec 100 millions de clients, K-Means "
         "passe à l'échelle nativement ; DBSCAN exigerait un partitionnement adaptatif.")

# ============================================================================= 16. Recommandations
s = nouvelle()
titre(s, "Recommandations : six actions priorisées")
tableau(s, 0.6, 1.4, 12.1, ["#", "Action", "Cible", "CA en jeu", "Quand"],
        [[r.priorite, r.action, f"{r.cible} ({fr(r.nb_clients)} clients)", f"{fr(r.ca_en_jeu / 1e6, 2)} M£", r.horizon]
         for r in plan.itertuples()],
        [0.5, 5.3, 2.9, 1.5, 1.9], taille=14, hauteur_ligne=0.62)
texte(s, 0.6, 6.0, 12.1, 0.9, "KPIs : taux de réachat à 90 j, taux de réactivation, panier moyen, CA incrémental contre un groupe témoin de 10 %",
      taille=14, italique=True, couleur=GRIS)
notes(s, "Les segments se traduisent en six actions. Première priorité : les 213 Champions en retard sur leur propre "
         "rythme d'achat, qui pèsent 1,9 million de livres ; une relance personnalisée coûte peu et l'enjeu est "
         "urgent. Ensuite, confier les 345 comptes atypiques à un chargé de comptes. Puis réactiver les réguliers avant "
         "la haute saison, automatiser l'accueil des nouveaux clients, diagnostiquer les annulations, et ne faire "
         "qu'une campagne à bas coût pour les clients perdus. Chaque action est mesurée contre un groupe témoin.")

# ============================================================================= 17. Conclusion
s = nouvelle(NAVY)
titre(s, "Conclusion", sombre=True)
for i, (v, l) in enumerate([("5", "segments stables et actionnables (K-Means + PCA, ARI ≈ 0,99)"),
                            ("77 %", "du CA réalisé par 23 % des clients : les Champions"),
                            ("1,000", "ARI entre DBSCAN distribué et DBSCAN exact")]):
    carte(s, 0.6 + i * 4.15, 1.7, 3.9, 2.6, v, l, couleur=RGBColor(0xF4, 0x72, 0x30), fond=RGBColor(0x26, 0x3A, 0x5A),
          taille_valeur=40, couleur_libelle=BLANC)
texte(s, 0.6, 4.75, 12.1, 2.2, ["• Les données d'abord : doublon caché, annulations appariées, variables justifiées",
                                "• Deux méthodes complémentaires : segmenter (K-Means) et détecter les atypiques (DBSCAN)",
                                "• Perspectives : marge et catégories de produits, tests A/B, rescoring mensuel, HDBSCAN"],
      taille=17, couleur=BLANC)
notes(s, "Pour conclure : le travail sur les données a été déterminant, avec le doublon caché, l'appariement des "
         "annulations et des variables justifiées par le métier. K-Means avec PCA fournit cinq segments stables et "
         "directement exploitables. DBSCAN, que nous avons distribué sans perte d'exactitude, ne segmente pas cette "
         "base continue, mais il isole des comptes atypiques qui pèsent 28 % du CA. Les deux méthodes sont "
         "complémentaires. Les suites naturelles : enrichir les données, mesurer l'effet des actions par tests A/B, et "
         "industrialiser le rescoring.")

# ============================================================================= 18. Questions
s = nouvelle(NAVY)
texte(s, 0.8, 2.4, 11.7, 1.4, "Merci de votre attention", taille=44, couleur=BLANC, gras=True, police=TITRE_POLICE,
      align=PP_ALIGN.CENTER)
texte(s, 0.8, 3.9, 11.7, 0.8, "Questions ?", taille=30, couleur=RGBColor(0xF4, 0x72, 0x30), align=PP_ALIGN.CENTER,
      police=TITRE_POLICE)
texte(s, 0.8, 5.6, 11.7, 0.8, "Code, notebooks et rapport : projet6_segmentation/", taille=16,
      couleur=RGBColor(0xCA, 0xDC, 0xFC), align=PP_ALIGN.CENTER, italique=True)
notes(s, "Merci. Je suis à votre disposition pour vos questions. Points à préparer : pourquoi k = 5 plutôt que 4 "
         "(stabilité) ; pourquoi StandardScaler ; pourquoi le DBSCAN distribué est exact (un point cœur local est "
         "toujours un point cœur global, et les clusters sont fusionnés par les cœurs partagés) ; pourquoi il est plus "
         "lent ici (frais fixes de Spark et sérialisation Python) ; et le passage à 100 millions de clients.")

sortie = RACINE / "presentation" / "presentation_technique.pptx"
prs.save(sortie)
print("Présentation écrite :", sortie, "—", len(prs.slides), "diapositives")

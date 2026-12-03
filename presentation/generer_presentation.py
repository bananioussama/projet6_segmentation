"""
generer_presentation.py — Présentation orale « grand public » : presentation/presentation.pptx

Style moderne (thème IA / données, fond sombre), langage simple, abréviations expliquées,
navigation interactive (sommaire cliquable, boutons Sommaire / Lexique, transitions en fondu).
Les chiffres sont lus dans outputs/ (résultats des notebooks).
La version technique détaillée est produite par generer_presentation_technique.py.

Exécution : python presentation/generer_presentation.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

RACINE = Path(__file__).resolve().parents[1]
FIG, OUT = RACINE / "figures", RACINE / "outputs"
ASSETS = RACINE / "presentation" / "assets"
ASSETS.mkdir(exist_ok=True)

# ----------------------------------------------------------------------------- charte
FOND = RGBColor(0x0B, 0x11, 0x20)
CARTE = RGBColor(0x15, 0x1F, 0x36)
BORD = RGBColor(0x2A, 0x37, 0x55)
CYAN = RGBColor(0x22, 0xD3, 0xEE)
VIOLET = RGBColor(0xA7, 0x8B, 0xFA)
VERT = RGBColor(0x34, 0xD3, 0x99)
ORANGE = RGBColor(0xFB, 0x92, 0x3C)
ROSE = RGBColor(0xF4, 0x72, 0xB6)
TEXTE = RGBColor(0xE5, 0xE7, 0xEB)
DISCRET = RGBColor(0x94, 0xA3, 0xB8)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
SEGMENTS = [RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x00, 0xB8, 0x94),
            RGBColor(0xF2, 0xA6, 0x00), RGBColor(0xEE, 0x7F, 0xAC)]   # mêmes couleurs que les figures
POLICE_TITRE, POLICE = "Segoe UI Semibold", "Segoe UI"


def fr(x, d=0):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def lire(nom):
    return pd.read_csv(OUT / nom, encoding="utf-8-sig")


# ----------------------------------------------------------------------------- fond « réseau de données »
def creer_fond(nom, densite=70, graine=42):
    """Fond sombre avec un léger dégradé et un réseau de points reliés (motif IA / données)."""
    rng = np.random.default_rng(graine)
    fig = plt.figure(figsize=(16, 9), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis("off")
    degrade = np.linspace(0, 1, 256).reshape(1, -1)
    ax.imshow(degrade, extent=[0, 16, 0, 9], cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
        "f", ["#0B1120", "#111A33", "#0B1120"]), aspect="auto", zorder=0)
    pts = rng.uniform([0, 0], [16, 9], size=(densite, 2))
    pts = pts[(pts[:, 0] > 10.5) | (pts[:, 1] < 1.6) | (pts[:, 1] > 8.2)]       # motif discret sur les bords
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = np.linalg.norm(pts[i] - pts[j])
            if d < 1.6:
                ax.plot(*zip(pts[i], pts[j]), color="#22D3EE", alpha=0.10 * (1.6 - d), linewidth=0.8, zorder=1)
    ax.scatter(pts[:, 0], pts[:, 1], s=rng.uniform(4, 22, len(pts)), color="#22D3EE", alpha=0.35, zorder=2)
    ax.scatter(pts[::5, 0], pts[::5, 1], s=40, color="#A78BFA", alpha=0.35, zorder=2)
    fig.savefig(ASSETS / nom, dpi=120)
    plt.close(fig)
    return ASSETS / nom


FOND_IMG = creer_fond("fond_ia.png")
FOND_TITRE = creer_fond("fond_ia_titre.png", densite=160, graine=7)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VIDE = prs.slide_layouts[6]
DIAPOS, SECTIONS = [], {}


def nouvelle(image_fond=FOND_IMG, section=None):
    s = prs.slides.add_slide(VIDE)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = FOND
    s.shapes.add_picture(str(image_fond), 0, 0, prs.slide_width, prs.slide_height)
    DIAPOS.append(s)
    if section and section not in SECTIONS:
        SECTIONS[section] = s
    # transition en fondu
    trans = etree.SubElement(s._element, qn("p:transition"), spd="med")
    etree.SubElement(trans, qn("p:fade"))
    return s


def texte(s, x, y, w, h, contenu, taille=16, couleur=TEXTE, gras=False, police=POLICE, align=PP_ALIGN.LEFT,
          ancre=MSO_ANCHOR.TOP, italique=False, espace=6):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancre
    tf.margin_left = tf.margin_right = Inches(0.04)
    for i, l in enumerate(contenu if isinstance(contenu, list) else [contenu]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(espace)
        morceaux = l if isinstance(l, list) else [(l, couleur, gras)]
        for t, c, g in morceaux:
            r = p.add_run()
            r.text = t
            r.font.size, r.font.name, r.font.bold, r.font.italic = Pt(taille), police, g, italique
            r.font.color.rgb = c
    return tb


def boite(s, x, y, w, h, fond=CARTE, bord=BORD, rayon=0.10, epaisseur=1.0):
    f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    f.adjustments[0] = rayon
    f.fill.solid()
    f.fill.fore_color.rgb = fond
    if bord is None:
        f.line.fill.background()
    else:
        f.line.color.rgb = bord
        f.line.width = Pt(epaisseur)
    f.shadow.inherit = False
    return f


def pastille(s, x, y, d, contenu, couleur, taille=16):
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = couleur
    c.line.fill.background()
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = contenu
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(taille), True, POLICE_TITRE, FOND
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return c


def titre(s, t, etiquette=None, couleur_etiquette=CYAN):
    if etiquette:
        texte(s, 0.65, 0.32, 8, 0.4, etiquette.upper(), taille=13, couleur=couleur_etiquette, gras=True)
    texte(s, 0.65, 0.62, 12.0, 0.9, t, taille=32, couleur=BLANC, police=POLICE_TITRE)


def chiffre(s, x, y, w, h, valeur, libelle, couleur=CYAN, taille=34):
    boite(s, x, y, w, h)
    texte(s, x + 0.25, y + 0.15, w - 0.5, h * 0.5, valeur, taille=taille, couleur=couleur, police=POLICE_TITRE,
          ancre=MSO_ANCHOR.BOTTOM)
    texte(s, x + 0.25, y + h * 0.55, w - 0.5, h * 0.43, libelle, taille=14, couleur=TEXTE)


def figure(s, nom, x, y, w, h):
    """Figure sur une « carte » blanche arrondie (les figures du projet ont un fond blanc)."""
    boite(s, x, y, w, h, fond=BLANC, bord=None, rayon=0.04)
    with Image.open(FIG / nom) as im:
        ratio = im.width / im.height
    bw, bh = w - 0.3, h - 0.3
    lw, lh = (bh * ratio, bh) if bw / bh > ratio else (bw, bw / ratio)
    s.shapes.add_picture(str(FIG / nom), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2), Inches(lw), Inches(lh))


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t


def styler_graphique(ch, legende=False):
    ch.font.size = Pt(13)
    ch.font.color.rgb = TEXTE
    ch.font.name = POLICE
    ch.has_legend = legende
    if legende:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.color.rgb = TEXTE
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = BORD
    va.format.line.fill.background()
    va.tick_labels.font.color.rgb = DISCRET
    ca = ch.category_axis
    ca.format.line.color.rgb = BORD
    ca.tick_labels.font.color.rgb = TEXTE


# ----------------------------------------------------------------------------- données
syn = lire("segments_06_synthese_noms.csv").set_index("segment")
med = lire("segments_01_profils_medians.csv").set_index("segment")
stab = lire("kmeans_02_stabilite_ari.csv")
ari = stab[stab.espace.str.startswith("avec PCA")].set_index("k").ari_moyen
dbp = lire("dbscan_03_profils_groupes.csv").set_index("groupe")
scal = lire("scalabilite_01_temps_volume.csv")
plan = lire("recommandations_03_plan_action.csv")
pca_var = lire("pca_01_variance_expliquee.csv")
bruit = dbp.loc["Bruit (atypiques)"]
NOMS_SIMPLES = {1: "Champions", 2: "Réguliers à risque", 3: "Retours fréquents", 4: "Nouveaux clients", 5: "Clients perdus"}
PHRASES = {1: "achètent souvent, beaucoup et récemment", 2: "achetaient bien, mais ne sont pas revenus pour Noël",
           3: "annulent souvent leurs commandes", 4: "viennent d'arriver, souvent un seul achat",
           5: "plus aucun achat depuis plus d'un an"}

# ============================================================================= 1. Titre
s = nouvelle(FOND_TITRE)
s.shapes.add_picture(str(ASSETS / "logo_emsi_blanc.png"), Inches(0.9), Inches(0.4), height=Inches(1.0))   # logo EMSI
texte(s, 0.9, 1.7, 9.5, 0.5, "MODULE BIG DATA · PROJET 6 · 2026-2027", taille=14, couleur=CYAN, gras=True)
texte(s, 0.9, 2.15, 9.8, 1.9, "Mieux connaître ses clients grâce à l'IA", taille=46, couleur=BLANC, police=POLICE_TITRE)
texte(s, 0.9, 3.95, 9.5, 0.9, "Regrouper automatiquement 5 832 clients d'un site e-commerce pour mieux cibler les campagnes marketing",
      taille=19, couleur=TEXTE)
texte(s, 0.9, 5.0, 9.5, 0.4, "RÉALISÉ PAR", taille=13, couleur=CYAN, gras=True)
for i, nom in enumerate(["BANANI Oussama", "ESSIFI Aymene", "LANOUARI Mouna", "ZIDANI Rihab"]):
    texte(s, 0.9 + (i % 2) * 3.6, 5.4 + (i // 2) * 0.45, 3.5, 0.45, nom, taille=17, couleur=BLANC, gras=True)
texte(s, 0.9, 6.45, 9.5, 0.4, "Outils : Apache Spark · Python · Machine Learning", taille=13, couleur=DISCRET)
notes(s, "Bonjour à tous. Nous sommes Oussama Banani, Aymene Essifi, Mouna Lanouari et Rihab Zidani, et nous allons "
         "vous présenter notre projet du module Big Data. Il répond à une question simple : comment une entreprise "
         "peut-elle mieux connaître ses clients pour leur envoyer les bonnes offres ? Nous avons utilisé l'intelligence "
         "artificielle pour regrouper automatiquement les clients d'un site e-commerce selon leurs habitudes d'achat, puis "
         "nous avons transformé ces groupes en actions marketing concrètes.")

# ============================================================================= 2. Sommaire (interactif)
s_sommaire = nouvelle()
titre(s_sommaire, "Sommaire", "Cliquez sur une partie pour y aller")
PARTIES = [("1", "Le problème", "Pourquoi segmenter les clients ?", CYAN, "probleme"),
           ("2", "Les données", "1 million de lignes d'achats", CYAN, "donnees"),
           ("3", "La méthode", "De l'achat brut au groupe de clients", VIOLET, "methode"),
           ("4", "Les résultats", "5 groupes de clients et des clients hors norme", VIOLET, "resultats"),
           ("5", "Les recommandations", "Que doit faire l'équipe marketing ?", VERT, "reco"),
           ("?", "Lexique", "Toutes les abréviations expliquées", ORANGE, "lexique")]
CARTES_SOMMAIRE = []
for i, (n, t, st, c, cle) in enumerate(PARTIES):
    x, y = 0.65 + (i % 3) * 4.05, 1.75 + (i // 3) * 2.55
    f = boite(s_sommaire, x, y, 3.8, 2.3)
    pastille(s_sommaire, x + 0.3, y + 0.3, 0.75, n, c, taille=22)
    texte(s_sommaire, x + 0.3, y + 1.15, 3.3, 0.5, t, taille=21, couleur=BLANC, police=POLICE_TITRE)
    texte(s_sommaire, x + 0.3, y + 1.65, 3.3, 0.6, st, taille=14, couleur=DISCRET)
    CARTES_SOMMAIRE.append((f, cle))
notes(s_sommaire, "Voici le plan. Il est interactif : je peux cliquer sur une partie pour y aller directement, et "
                  "chaque diapositive a un bouton pour revenir ici ou pour ouvrir le lexique des abréviations. Nous "
                  "allons voir le problème, les données, la méthode, les résultats et enfin les recommandations.")

# ============================================================================= 3. Le problème
s = nouvelle(section="probleme")
titre(s, "Tous les clients reçoivent la même publicité", "1 · Le problème")
for i, (t, d) in enumerate([("Les meilleurs clients", "reçoivent des réductions inutiles : de l'argent perdu"),
                            ("Les clients qui partent", "ne sont pas repérés à temps"),
                            ("Grossistes et particuliers", "reçoivent exactement le même message")]):
    y = 1.85 + i * 1.45
    boite(s, 0.65, y, 6.2, 1.25)
    pastille(s, 0.9, y + 0.3, 0.65, "!", ORANGE, taille=20)
    texte(s, 1.8, y + 0.18, 4.9, 0.45, t, taille=18, couleur=BLANC, gras=True)
    texte(s, 1.8, y + 0.62, 4.9, 0.5, d, taille=15, couleur=DISCRET)
boite(s, 7.3, 1.85, 5.4, 4.15, bord=CYAN, epaisseur=1.5)
texte(s, 7.65, 2.1, 4.8, 0.5, "NOTRE MISSION", taille=14, couleur=CYAN, gras=True)
texte(s, 7.65, 2.55, 4.8, 1.3, "Trouver des groupes de clients qui se ressemblent, pour adapter chaque campagne",
      taille=20, couleur=BLANC, police=POLICE_TITRE)
texte(s, 7.65, 3.95, 4.8, 1.9, [[("Objectifs : ", CYAN, True), ("fidéliser · faire revenir · faire acheter plus", TEXTE, False)],
                                [("Méthode : ", CYAN, True), ("apprentissage non supervisé — l'IA trouve les groupes toute seule, "
                                                             "sans exemples donnés à l'avance", TEXTE, False)]], taille=15)
notes(s, "Le problème de départ : l'entreprise envoie la même publicité à tout le monde. Résultat : elle donne des "
         "réductions à des clients qui auraient acheté de toute façon, elle ne voit pas partir ceux qui décrochent, et "
         "elle parle de la même façon aux grossistes et aux particuliers. Notre mission est de trouver des groupes de "
         "clients semblables. On parle d'apprentissage non supervisé, car on ne donne aucun exemple à l'IA : c'est "
         "elle qui découvre les groupes.")

# ============================================================================= 4. Les données
s = nouvelle(section="donnees")
titre(s, "Deux ans d'achats sur un site anglais de cadeaux", "2 · Les données")
for i, (v, l, c) in enumerate([("1 067 371", "lignes d'achats", CYAN),
                               ("5 942", "clients identifiés", VIOLET),
                               ("43", "pays, dont 85 % des ventes au Royaume-Uni", VERT),
                               ("2 ans", "de décembre 2009 à décembre 2011", ORANGE)]):
    chiffre(s, 0.65 + i * 3.08, 1.8, 2.85, 1.75, v, l, c, taille=32)
texte(s, 0.65, 3.85, 12, 0.45, "CE QUE CONTIENT CHAQUE LIGNE", taille=14, couleur=CYAN, gras=True)
for i, (t, d) in enumerate([("Facture", "numéro de commande"), ("Produit", "code + description"), ("Quantité", "nombre d'articles"),
                            ("Prix", "en livres sterling (£)"), ("Date", "jour et heure"), ("Client", "identifiant"),
                            ("Pays", "du client")]):
    x = 0.65 + i * 1.74
    boite(s, x, 4.35, 1.6, 1.25)
    texte(s, x + 0.1, 4.5, 1.4, 0.45, t, taille=16, couleur=BLANC, gras=True, align=PP_ALIGN.CENTER)
    texte(s, x + 0.1, 4.95, 1.4, 0.6, d, taille=12, couleur=DISCRET, align=PP_ALIGN.CENTER)
texte(s, 0.65, 5.9, 12, 0.9, "Source : jeu de données public « Online Retail II » (UCI, université de Californie). "
      "Pic des ventes chaque année en novembre, avant Noël.", taille=14, couleur=DISCRET, italique=True)
notes(s, "Les données sont réelles et publiques : un million de lignes d'achats d'un site anglais qui vend des cadeaux "
         "et de la décoration, sur deux ans. Chaque ligne est un produit acheté, avec la facture, le produit, la "
         "quantité, le prix, la date, le client et son pays. On y trouve environ 6 000 clients identifiés, dans 43 pays. "
         "Les ventes sont très saisonnières : elles explosent en novembre, avant Noël.")

# ============================================================================= 5. La méthode (pipeline)
s = nouvelle(section="methode")
titre(s, "La méthode en 5 étapes", "3 · La méthode", VIOLET)
ETAPES = [("Nettoyer", "enlever les erreurs, doublons et achats anonymes"),
          ("Résumer", "une fiche de 8 indicateurs par client"),
          ("Simplifier", "même échelle pour tous, puis 8 → 4 indicateurs"),
          ("Regrouper", "l'IA forme les groupes de clients"),
          ("Décider", "un nom et une action par groupe")]
for i, (t, d) in enumerate(ETAPES):
    x = 0.65 + i * 2.5
    boite(s, x, 2.0, 2.25, 3.0)
    pastille(s, x + 0.75, 2.3, 0.75, str(i + 1), VIOLET if i < 4 else VERT, taille=22)
    texte(s, x + 0.15, 3.25, 1.95, 0.5, t, taille=19, couleur=BLANC, police=POLICE_TITRE, align=PP_ALIGN.CENTER)
    texte(s, x + 0.15, 3.8, 1.95, 1.1, d, taille=14, couleur=DISCRET, align=PP_ALIGN.CENTER)
    if i < 4:
        fl = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.27), Inches(3.35), Inches(0.21), Inches(0.3))
        fl.fill.solid()
        fl.fill.fore_color.rgb = VIOLET
        fl.line.fill.background()
boite(s, 0.65, 5.4, 12.0, 1.0, bord=VIOLET)
texte(s, 0.95, 5.55, 11.5, 0.75, [[("Outil : Apache Spark", VIOLET, True),
                                   (" — un logiciel « Big Data » qui découpe le travail en morceaux traités en parallèle. "
                                    "La même méthode fonctionnerait avec des millions de clients.", TEXTE, False)]], taille=15)
notes(s, "La méthode tient en cinq étapes. On nettoie les données, on résume chaque client en une fiche de huit "
         "indicateurs, on simplifie ces fiches, on laisse l'IA former les groupes, et enfin on donne un nom et une "
         "action à chaque groupe. Tout est fait avec Apache Spark, un outil Big Data qui répartit les calculs : c'est ce "
         "qui permettrait de traiter des millions de clients.")

# ============================================================================= 6. Préparer les données
s = nouvelle()
titre(s, "Étapes 1-2 : nettoyer, puis résumer chaque client", "3 · La méthode", VIOLET)
texte(s, 0.65, 1.6, 5.8, 0.45, "DU BRUT AU PROPRE", taille=14, couleur=CYAN, gras=True)
for i, (v, l, largeur) in enumerate([("1 067 371", "lignes brutes", 5.8), ("1 044 848", "après fusion (doublon caché retiré)", 5.4),
                                     ("794 183", "lignes propres", 4.4), ("5 832", "fiches clients", 3.2)]):
    y = 2.1 + i * 0.95
    b = boite(s, 0.65 + (5.8 - largeur) / 2, y, largeur, 0.8, fond=CARTE, bord=CYAN if i == 3 else BORD)
    texte(s, 0.65 + (5.8 - largeur) / 2 + 0.2, y + 0.12, largeur - 0.4, 0.6,
          [[(v + "  ", CYAN if i == 3 else BLANC, True), (l, DISCRET, False)]], taille=15, align=PP_ALIGN.CENTER)
texte(s, 0.65, 6.0, 5.8, 0.9, "Retirés : achats sans client, frais de port, doublons. Les commandes annulées sont "
      "« déduites » au lieu d'être ignorées.", taille=13, couleur=DISCRET)
texte(s, 6.95, 1.6, 5.8, 0.45, "LA FICHE D'UN CLIENT : 8 INDICATEURS", taille=14, couleur=CYAN, gras=True)
INDICS = [("Récence", "jours depuis le dernier achat"), ("Fréquence", "nombre de commandes"),
          ("Montant", "total dépensé (£)"), ("Panier moyen", "dépense par commande"),
          ("Produits", "nombre d'articles différents"), ("Ancienneté", "jours depuis le 1er achat"),
          ("Rythme", "jours entre deux achats"), ("Annulations", "part des commandes annulées")]
for i, (t, d) in enumerate(INDICS):
    x, y = 6.95 + (i % 2) * 2.95, 2.1 + (i // 2) * 1.0
    boite(s, x, y, 2.8, 0.85)
    texte(s, x + 0.15, y + 0.06, 2.5, 0.4, t, taille=15, couleur=BLANC, gras=True)
    texte(s, x + 0.15, y + 0.43, 2.5, 0.4, d, taille=12, couleur=DISCRET)
texte(s, 6.95, 6.15, 5.8, 0.6, [[("RFM", VIOLET, True), (" = Récence, Fréquence, Montant : la base du marketing client", TEXTE, False)]],
      taille=14)
notes(s, "Première étape : nettoyer. Sur un million de lignes, on garde environ 800 000 lignes propres. On a "
         "notamment découvert un doublon caché de 22 000 lignes, dû au fichier Excel d'origine. Deuxième étape : on "
         "résume chaque client en une fiche de huit indicateurs, comme sa récence, c'est-à-dire le nombre de jours depuis "
         "son dernier achat, sa fréquence, le montant dépensé, ou son taux d'annulation. Les trois premiers forment le "
         "fameux RFM du marketing.")

# ============================================================================= 7. Simplifier
s = nouvelle()
titre(s, "Étape 3 : mettre à la même échelle, puis simplifier", "3 · La méthode", VIOLET)
for i, (t, d, c) in enumerate([
        ("Même échelle", "Comparer « 300 jours » et « 4 commandes », c'est comme comparer des kilomètres et des grammes. "
                         "On met tous les indicateurs sur la même règle : c'est la normalisation.", CYAN),
        ("PCA : 8 → 4", f"La PCA (Analyse en Composantes Principales) résume les 8 indicateurs en 4, en gardant "
                        f"{fr(pca_var.variance_cumulee_pct.iloc[3], 1)} % de l'information. Moins de bruit, calculs plus "
                        "rapides, et on peut dessiner les clients.", VIOLET)]):
    y = 1.75 + i * 2.55
    boite(s, 0.65, y, 4.9, 2.35)
    texte(s, 0.95, y + 0.2, 4.4, 0.5, t, taille=20, couleur=c, police=POLICE_TITRE)
    texte(s, 0.95, y + 0.75, 4.4, 1.5, d, taille=14, couleur=TEXTE)
figure(s, "fig17_pca_projection_clients.png", 5.85, 1.75, 6.85, 3.6)
texte(s, 5.85, 5.5, 6.85, 1.2, ["Chaque point est un client.",
                                "Plus il est à droite, plus il dépense ; plus il est foncé à droite, plus son dernier achat est ancien."],
      taille=14, couleur=DISCRET)
notes(s, "Troisième étape. D'abord, on met tous les indicateurs à la même échelle, sinon les jours écraseraient tout le "
         "reste : c'est comme comparer des kilomètres et des grammes. Ensuite, la PCA, l'analyse en composantes "
         "principales, résume les huit indicateurs en quatre tout en gardant presque 90 % de l'information. Sur cette "
         "carte, chaque point est un client : à droite ceux qui dépensent le plus.")

# ============================================================================= T1. K-Means, c'est quoi ?
s = nouvelle()
titre(s, "Technique : K-Means, c'est quoi ?", "3 · La méthode — comment ça marche", VIOLET)
figure(s, "fig35_kmeans_explication.png", 0.65, 1.65, 12.0, 3.65)
for i, (t, d) in enumerate([("1. Les clients", "chaque point = un client, placé selon sa fiche"),
                            ("2. K centres", "on choisit K et on place K centres au hasard"),
                            ("3. Le plus proche", "chaque client rejoint le centre le plus proche"),
                            ("4. On recommence", "les centres vont au milieu de leur groupe, jusqu'à stabilité")]):
    x = 0.65 + i * 3.05
    boite(s, x, 5.45, 2.85, 1.35)
    texte(s, x + 0.15, 5.55, 2.6, 0.45, t, taille=15, couleur=CYAN, gras=True)
    texte(s, x + 0.15, 5.98, 2.6, 0.8, d, taille=13, couleur=TEXTE)
notes(s, "Comment fonctionne K-Means ? Imaginez que chaque point est un client. On choisit d'abord le nombre de groupes, "
         "K, et on place K centres au hasard. Ensuite, chaque client rejoint le centre le plus proche. Puis chaque centre "
         "se déplace au milieu de son groupe. On recommence ces deux gestes jusqu'à ce que plus rien ne bouge. C'est "
         "comme placer des points de rendez-vous et les déplacer jusqu'à ce que chacun soit au milieu de ses invités. "
         "Dans notre projet, on fait la même chose avec 5 832 clients et K égal 5. Les données de ce schéma sont fictives.")

# ============================================================================= T2. Choisir K : coude et silhouette
s = nouvelle()
titre(s, "Technique : comment choisir K ?", "3 · La méthode — comment ça marche", VIOLET)
figure(s, "fig18_kmeans_coude.png", 0.65, 1.6, 7.6, 2.55)
figure(s, "fig19_kmeans_silhouette.png", 0.65, 4.3, 7.6, 2.55)
for i, (t, lignes, c) in enumerate([
        ("La méthode du coude", ["La courbe mesure l'éparpillement des clients autour des centres.",
                                 "On cherche le « coude » : après K = 5, ajouter un groupe n'apporte presque plus rien."], CYAN),
        ("La silhouette", ["Note de −1 à 1 : plus elle est haute, plus les groupes sont bien séparés.",
                           "Elle est la plus haute à K = 4… mais K = 4 n'est pas stable (diapositive suivante)."], ORANGE)]):
    y = 1.6 + i * 2.7
    boite(s, 8.5, y, 4.2, 2.55)
    texte(s, 8.75, y + 0.15, 3.8, 0.5, t, taille=18, couleur=c, police=POLICE_TITRE)
    texte(s, 8.75, y + 0.7, 3.8, 1.8, lignes, taille=13, couleur=TEXTE, espace=6)
notes(s, "Pour choisir le nombre de groupes, on a testé K de 2 à 10 et on a regardé deux graphiques. En haut, la méthode "
         "du coude : la courbe descend toujours, mais on cherche le moment où elle s'aplatit. Ici, après 5 groupes, "
         "ajouter un groupe n'apporte presque plus rien. En bas, la silhouette : c'est une note de séparation des "
         "groupes. Elle est la meilleure à K égal 4, mais nous allons voir que K égal 4 n'est pas fiable.")

# ============================================================================= 8. Combien de groupes ?
s = nouvelle()
titre(s, "Le test décisif : la stabilité → K = 5", "3 · La méthode", VIOLET)
boite(s, 0.65, 1.7, 4.9, 4.95)
texte(s, 0.95, 1.9, 4.4, 0.5, "Pourquoi la stabilité ?", taille=19, couleur=CYAN, police=POLICE_TITRE)
texte(s, 0.95, 2.45, 4.4, 4.1, ["On relance K-Means 10 fois, avec des centres de départ différents.",
                                "Si les groupes changent d'un essai à l'autre, un client pourrait changer de groupe sans raison : "
                                "impossible à utiliser pour le marketing.",
                                [("Notre choix : ", VERT, True), ("K = 5, le seul nombre qui donne le même résultat à chaque essai, "
                                                                  "et un nombre de groupes facile à gérer pour le marketing.", TEXTE, False)]],
      taille=15, espace=10)
cd = CategoryChartData()
cd.categories = [f"K = {k}" for k in ari.index]
cd.add_series("Stabilité (%)", [round(100 * v) for v in ari.values])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(5.85), Inches(1.95), Inches(6.85), Inches(4.0), cd)
ch = gf.chart
styler_graphique(ch)
ch.has_title = False
pl = ch.plots[0]
pl.gap_width = 70
pl.has_data_labels = True
pl.data_labels.number_format = '0" %"'
pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.color.rgb = BLANC
pl.data_labels.font.size = Pt(14)
ch.value_axis.maximum_scale, ch.value_axis.minimum_scale = 110, 0
for i, k in enumerate(ari.index):
    pt = pl.series[0].points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = VERT if k == 5 else BORD
texte(s, 5.85, 1.6, 6.85, 0.4, "STABILITÉ : MÊME RÉSULTAT SUR 10 ESSAIS (ARI × 100)", taille=13, couleur=CYAN, gras=True)
texte(s, 5.85, 6.05, 6.85, 0.6, "ARI : note de 0 à 1 qui dit si deux regroupements sont identiques (1 = identiques).",
      taille=13, couleur=DISCRET, italique=True)
notes(s, "Le critère décisif est la stabilité. Pour chaque valeur de K, on a relancé l'algorithme dix fois avec des "
         "points de départ différents. Seul K égal 5 donne quasiment toujours le même résultat : 99 % "
         "de stabilité. Avec 4 ou 6, les groupes changent d'un essai à l'autre. On a donc choisi 5 groupes.")

# ============================================================================= 9. Les 5 groupes sur la carte
s = nouvelle(section="resultats")
titre(s, "Les 5 groupes de clients sur la carte", "4 · Les résultats", VIOLET)
figure(s, "fig21_kmeans_segments_pca.png", 0.65, 1.7, 12.0, 4.2)
for i in range(5):
    x = 0.65 + i * 2.45
    pastille(s, x, 6.2, 0.42, f"{i + 1}", SEGMENTS[i], taille=13)
    texte(s, x + 0.5, 6.18, 1.95, 0.5, NOMS_SIMPLES[i + 1], taille=14, couleur=TEXTE)
notes(s, "Voici le résultat sur la carte des clients : chaque couleur est un groupe trouvé par l'IA. On voit que les "
         "groupes découpent un nuage continu : il n'y a pas de frontière naturelle nette, mais des zones de clients "
         "semblables. Le petit groupe vert, les clients qui annulent beaucoup, n'apparaît clairement que sur la "
         "deuxième vue. À droite, la taille de chaque groupe.")

# ============================================================================= 10. Portrait des groupes
s = nouvelle()
titre(s, "23 % des clients font 77 % du chiffre d'affaires", "4 · Les résultats", VIOLET)
for i, (seg, r) in enumerate(syn.iterrows()):
    x = 0.65 + i * 2.45
    boite(s, x, 1.75, 2.3, 4.95, bord=SEGMENTS[i], epaisseur=2.2)
    texte(s, x + 0.2, 1.95, 1.95, 0.85, NOMS_SIMPLES[seg], taille=18, couleur=SEGMENTS[i], police=POLICE_TITRE)
    texte(s, x + 0.2, 2.85, 1.95, 0.8, f"{fr(r.part_ca_pct, 0)} %", taille=36, couleur=BLANC, police=POLICE_TITRE)
    texte(s, x + 0.2, 3.6, 1.95, 0.4, "du chiffre d'affaires", taille=13, couleur=DISCRET)
    texte(s, x + 0.2, 4.1, 1.95, 0.4, f"{fr(r.part_clients_pct, 0)} % des clients", taille=14, couleur=TEXTE, gras=True)
    texte(s, x + 0.2, 4.6, 1.95, 1.0, PHRASES[seg], taille=14, couleur=TEXTE)
    m = med.loc[seg]
    texte(s, x + 0.2, 5.75, 1.95, 0.8, f"dernier achat : {fr(m.Recency)} j", taille=12, couleur=DISCRET)
notes(s, "Voici le portrait des cinq groupes. Les Champions : moins d'un quart des clients, mais 77 % du chiffre "
         "d'affaires ; ils achètent souvent et récemment. Les Réguliers à risque achetaient bien, mais ne sont pas revenus "
         "pour la saison de Noël. Un petit groupe annule souvent ses commandes. Les Nouveaux clients viennent d'arriver. "
         "Et les Clients perdus n'ont plus rien acheté depuis plus d'un an.")

# ============================================================================= T3. Lire le radar
s = nouvelle()
titre(s, "Technique : lire le portrait d'un groupe", "4 · Les résultats — comment lire le graphique", VIOLET)
figure(s, "fig24_segments_radar.png", 0.65, 1.6, 12.0, 3.1)
for i, (t, d) in enumerate([("Chaque branche", "= un indicateur (activité, fréquence, montant, panier, produits…)"),
                            ("Le cercle en pointillés", "= le client moyen (50 sur 100)"),
                            ("Une forme grande", "= un groupe au-dessus de la moyenne : les Champions (groupe 1)"),
                            ("Une forme petite", "= un groupe peu actif : les Clients perdus (groupe 5)")]):
    x, y = 0.65 + (i % 2) * 6.1, 4.95 + (i // 2) * 0.95
    boite(s, x, y, 5.9, 0.82)
    texte(s, x + 0.2, y + 0.18, 5.6, 0.5, [[(t + " ", CYAN, True), (d, TEXTE, False)]], taille=14)
notes(s, "Ce graphique en radar résume chaque groupe. Chaque branche est un indicateur, et le cercle en pointillés "
         "représente le client moyen. Plus la forme est grande, plus le groupe est actif et rapporte : le groupe 1, "
         "les Champions, déborde partout. Le groupe 3 a une seule pointe, vers le taux d'annulation : ce sont les clients "
         "qui annulent beaucoup. Le groupe 5, tout petit, correspond aux clients perdus.")

# ============================================================================= T4. DBSCAN, c'est quoi ?
s = nouvelle()
titre(s, "Technique : DBSCAN, c'est quoi ?", "4 · Les résultats — comment ça marche", VIOLET)
figure(s, "fig36_dbscan_explication.png", 0.65, 1.6, 7.9, 3.4)
for i, (t, d, c) in enumerate([("eps", "le rayon du cercle autour de chaque client", CYAN),
                               ("minPts", "nombre minimum de voisins (ici 5)", CYAN),
                               ("Point cœur", "assez de voisins : il forme un groupe dense", VERT),
                               ("Point frontière", "peu de voisins, mais à côté d'un point cœur", RGBColor(0xF2, 0xA6, 0x00)),
                               ("Bruit", "isolé de tous : client atypique", ROSE)]):
    y = 1.6 + i * 0.95
    boite(s, 8.8, y, 3.9, 0.82)
    texte(s, 9.0, y + 0.06, 3.6, 0.4, t, taille=15, couleur=c, gras=True)
    texte(s, 9.0, y + 0.42, 3.6, 0.4, d, taille=12, couleur=TEXTE)
texte(s, 0.65, 5.2, 7.9, 1.6, ["Différence avec K-Means : pas besoin de choisir le nombre de groupes, et les clients isolés "
                               "ne sont forcés dans aucun groupe.", "Données fictives pour illustrer le principe."],
      taille=14, couleur=TEXTE, espace=8)
notes(s, "DBSCAN fonctionne autrement. On trace un cercle de rayon eps autour de chaque client. Si le cercle contient au "
         "moins minPts voisins, le client est un point cœur, au centre d'une zone dense. S'il a peu de voisins mais "
         "touche un point cœur, c'est un point frontière. Et s'il est isolé de tous, c'est du bruit, c'est-à-dire un "
         "client atypique. Contrairement à K-Means, on n'a pas besoin de choisir le nombre de groupes, et les clients "
         "atypiques ne sont pas forcés dans un groupe.")

# ============================================================================= T5. DBSCAN distribué
s = nouvelle()
titre(s, "Technique : notre DBSCAN sur Spark", "4 · Les résultats — comment ça marche", VIOLET)
figure(s, "fig28_schema_dbscan_distribue.png", 0.65, 1.6, 7.9, 3.4)
for i, (t, d) in enumerate([("1. Découper", "la carte des clients en cases"),
                            ("2. Ajouter une marge", "copier les clients du bord à côté"),
                            ("3. Calculer en parallèle", "un DBSCAN par case, en même temps"),
                            ("4. Recoller", "réunir les groupes qui se touchent")]):
    y = 1.6 + i * 0.86
    boite(s, 8.8, y, 3.9, 0.76)
    texte(s, 9.0, y + 0.05, 3.6, 0.35, t, taille=14, couleur=CYAN, gras=True)
    texte(s, 9.0, y + 0.38, 3.6, 0.38, d, taille=12, couleur=TEXTE)
boite(s, 0.65, 5.25, 12.05, 1.45, bord=VERT)
texte(s, 0.95, 5.4, 11.5, 1.2, [[("Pourquoi ? ", VERT, True), ("DBSCAN n'existe pas dans Spark : il a besoin des voisins de chaque "
                                                              "client, qui peuvent être dans un autre morceau de données.", TEXTE, False)],
                                [("Résultat : ", VERT, True), ("ARI = 1, notre version donne exactement le même résultat que la "
                                                               "version classique.", TEXTE, False)]], taille=15, espace=8)
notes(s, "DBSCAN n'existe pas dans Spark, car il a besoin des voisins de chaque client, et ces voisins peuvent se trouver "
         "dans un autre morceau de données. Nous avons donc écrit notre propre version en quatre étapes : on découpe la "
         "carte en cases, on ajoute une marge pour que chaque case connaisse ses voisins proches, on lance DBSCAN dans "
         "chaque case en parallèle, puis on recolle les groupes qui se touchent. Le résultat est exactement le même que "
         "la version classique : un ARI de 1.")

# ============================================================================= 11. DBSCAN
s = nouvelle()
titre(s, "DBSCAN sur nos clients : les comptes hors norme", "4 · Les résultats", VIOLET)
figure(s, "fig29_dbscan_resultats.png", 0.65, 1.7, 7.9, 3.45)
texte(s, 0.65, 5.35, 7.9, 1.5, [[("DBSCAN ", CYAN, True), ("regroupe les clients qui ont beaucoup de voisins proches, et signale "
                                                          "ceux qui sont isolés : les clients atypiques (en orange).", TEXTE, False)],
                                [("Version Spark écrite pour ce projet : ", CYAN, True),
                                 ("résultat 100 % identique à la version classique.", TEXTE, False)]], taille=15, espace=8)
chiffre(s, 8.85, 1.7, 3.85, 1.6, f"{fr(bruit.nb_clients)}", "clients atypiques repérés", ORANGE)
chiffre(s, 8.85, 3.45, 3.85, 1.6, f"{fr(bruit.part_ca_pct, 0)} %", "du chiffre d'affaires", ORANGE)
chiffre(s, 8.85, 5.2, 3.85, 1.6, "Grossistes", "gros comptes souvent étrangers, et clients qui annulent",
        CYAN, taille=26)
notes(s, "On a aussi testé une deuxième IA, DBSCAN. Elle regarde la densité : les clients entourés de nombreux voisins "
         "forment un groupe, et ceux qui sont isolés sont signalés comme atypiques. Elle ne fait pas de bons groupes "
         "marketing ici, mais elle repère 345 clients hors norme qui pèsent 28 % du chiffre d'affaires : surtout de très "
         "gros grossistes. Comme DBSCAN n'existe pas dans Spark, nous avons écrit notre propre version distribuée, et elle "
         "donne exactement le même résultat que la version classique.")

# ============================================================================= 12. Quelle méthode ?
s = nouvelle()
titre(s, "Quelle IA choisir ? Les deux !", "4 · Les résultats", VIOLET)
CRITERES = [("Crée des groupes utiles au marketing", "✔", "✘"), ("Repère les clients hors norme", "✘", "✔"),
            ("Même résultat à chaque essai", "✔", "≈ sensible au réglage"), ("Facile à faire grandir (Big Data)", "✔", "≈ plus délicat")]
boite(s, 0.65, 1.75, 12.0, 4.0)
texte(s, 6.4, 1.95, 2.9, 0.5, "K-Means", taille=20, couleur=CYAN, police=POLICE_TITRE, align=PP_ALIGN.CENTER)
texte(s, 9.4, 1.95, 3.0, 0.5, "DBSCAN", taille=20, couleur=ORANGE, police=POLICE_TITRE, align=PP_ALIGN.CENTER)
for i, (c, a, b) in enumerate(CRITERES):
    y = 2.65 + i * 0.75
    texte(s, 1.0, y, 5.3, 0.5, c, taille=16, couleur=TEXTE)
    for x, v in [(6.4, a), (9.4, b)]:
        texte(s, x, y, 3.0, 0.5, v, taille=18 if len(v) == 1 else 14, align=PP_ALIGN.CENTER,
              couleur=VERT if v == "✔" else (ROSE if v == "✘" else DISCRET), gras=len(v) == 1)
boite(s, 0.65, 5.95, 12.0, 0.85, bord=VERT)
texte(s, 0.95, 6.08, 11.5, 0.6, [[("Recommandation : ", VERT, True),
                                  ("K-Means pour former les 5 groupes, DBSCAN pour repérer les comptes à suivre de près.", TEXTE, False)]],
      taille=16)
notes(s, "Alors, quelle IA choisir ? K-Means crée des groupes utiles au marketing, donne le même résultat à chaque essai, "
         "et passe facilement à de très grands volumes. DBSCAN, lui, est le meilleur pour repérer les clients hors "
         "norme, mais il est sensible à son réglage. Nous recommandons donc d'utiliser les deux : K-Means pour "
         "segmenter, DBSCAN pour repérer les comptes à suivre individuellement.")

# ============================================================================= 13. Passage à l'échelle
s = nouvelle()
titre(s, "Et avec 100 millions de clients ?", "4 · Les résultats", VIOLET)
cd = CategoryChartData()
cd.categories = list(scal.volume)
cd.add_series("K-Means (Spark)", [round(v, 1) for v in scal.kmeans_spark_s])
cd.add_series("DBSCAN (notre version Spark)", [round(v, 1) for v in scal.dbscan_distribue_s])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.65), Inches(2.05), Inches(7.3), Inches(4.0), cd)
ch = gf.chart
styler_graphique(ch, legende=True)
ch.plots[0].gap_width = 60
for serie, c in zip(ch.plots[0].series, [CYAN, ORANGE]):
    serie.format.fill.solid()
    serie.format.fill.fore_color.rgb = c
ch.value_axis.tick_labels.number_format = '0" s"'
ch.value_axis.tick_labels.number_format_is_linked = False
texte(s, 0.65, 1.6, 7.3, 0.4, f"DURÉE DE CALCUL, DE {fr(scal.n_points.min())} À {fr(scal.n_points.max())} CLIENTS", taille=13,
      couleur=CYAN, gras=True)
texte(s, 0.65, 6.15, 7.3, 0.6, "×5 et ×10 : données copiées pour simuler une plus grosse entreprise.", taille=13,
      couleur=DISCRET, italique=True)
for i, (t, d, c) in enumerate([
        ("K-Means : prêt", "Chaque machine calcule sa part, puis on additionne. Le temps reste stable quand les données grandissent.", VERT),
        ("DBSCAN : à adapter", "Les zones très denses surchargent une seule machine : il faudrait découper plus finement.", ORANGE)]):
    y = 1.75 + i * 2.5
    boite(s, 8.25, y, 4.45, 2.3)
    texte(s, 8.5, y + 0.2, 4.0, 0.5, t, taille=19, couleur=c, police=POLICE_TITRE)
    texte(s, 8.5, y + 0.75, 4.0, 1.5, d, taille=14, couleur=TEXTE)
notes(s, "Que se passerait-il avec beaucoup plus de clients ? On a mesuré les temps de calcul en augmentant les données "
         "jusqu'à dix fois. K-Means est prêt pour le Big Data : chaque machine calcule sa part, et le temps reste stable. "
         "DBSCAN est plus délicat : les zones où les clients sont très nombreux surchargent une seule machine. Avec 100 "
         "millions de clients, il faudrait découper l'espace plus finement.")

# ============================================================================= 14. Recommandations
s = nouvelle(section="reco")
titre(s, "6 actions pour l'équipe marketing", "5 · Les recommandations", VERT)
ACTIONS = [("Relancer les meilleurs clients qui décrochent", f"{fr(plan.nb_clients.iloc[0])} Champions · {fr(plan.ca_en_jeu.iloc[0] / 1e6, 1)} M£ en jeu"),
           ("Un conseiller dédié pour les comptes hors norme", f"{fr(plan.nb_clients.iloc[1])} clients · {fr(plan.ca_en_jeu.iloc[1] / 1e6, 1)} M£"),
           ("Relancer les réguliers avant Noël", "e-mail + catalogue en août-septembre"),
           ("Accueillir les nouveaux clients", "3 e-mails pour déclencher un 2ᵉ achat"),
           ("Comprendre les annulations", "contact du service client"),
           ("Une seule relance pour les clients perdus", "puis arrêt des envois")]
for i, (t, d) in enumerate(ACTIONS):
    x, y = 0.65 + (i % 2) * 6.1, 1.75 + (i // 2) * 1.5
    boite(s, x, y, 5.9, 1.3, bord=VERT if i < 2 else BORD, epaisseur=1.5 if i < 2 else 1)
    pastille(s, x + 0.25, y + 0.3, 0.7, str(i + 1), VERT if i < 2 else VIOLET, taille=20)
    texte(s, x + 1.15, y + 0.15, 4.6, 0.55, t, taille=16, couleur=BLANC, gras=True)
    texte(s, x + 1.15, y + 0.7, 4.6, 0.5, d, taille=14, couleur=DISCRET)
texte(s, 0.65, 6.4, 12, 0.6, [[("Mesurer l'effet : ", VERT, True),
                               ("10 % de chaque groupe ne reçoit rien (groupe témoin), pour comparer et prouver l'impact.", TEXTE, False)]],
      taille=15)
notes(s, "Concrètement, six actions, par ordre de priorité. Un : relancer tout de suite les 213 meilleurs clients qui "
         "commencent à décrocher, ils pèsent près de deux millions de livres. Deux : confier les clients hors norme à un "
         "conseiller dédié. Puis relancer les réguliers avant Noël, accueillir les nouveaux, comprendre les annulations, "
         "et ne faire qu'une relance pour les clients perdus. Pour prouver l'effet, on garde à chaque fois 10 % des "
         "clients sans campagne, pour comparer.")

# ============================================================================= 15. Conclusion
s = nouvelle()
titre(s, "Ce qu'il faut retenir", "Conclusion", VERT)
for i, (v, l, c) in enumerate([("5", "groupes de clients clairs, stables et utilisables", CYAN),
                               ("77 %", "du chiffre d'affaires vient des Champions", VIOLET),
                               (fr(bruit.nb_clients), "comptes hors norme à suivre de près", ORANGE)]):
    chiffre(s, 0.65 + i * 4.05, 1.75, 3.8, 2.1, v, l, c, taille=48)
texte(s, 0.65, 4.2, 12, 2.5, ["Des données bien préparées comptent autant que l'algorithme.",
                              "Deux IA complémentaires : K-Means pour regrouper, DBSCAN pour repérer l'exceptionnel.",
                              "Suite possible : ajouter la marge et les catégories de produits, tester les campagnes, "
                              "mettre à jour les groupes chaque mois."], taille=17, espace=12)
notes(s, "Pour conclure, trois messages. Un : l'IA a trouvé cinq groupes de clients clairs et stables. Deux : la valeur "
         "est très concentrée, les Champions font 77 % du chiffre d'affaires. Trois : 345 comptes hors norme méritent "
         "un suivi particulier. J'ai aussi appris que la préparation des données compte autant que l'algorithme. La suite "
         "serait d'enrichir les données et de tester les campagnes sur le terrain.")

# ============================================================================= 16. Questions
s = nouvelle(FOND_TITRE)
texte(s, 0.9, 2.3, 11.5, 1.3, "Merci de votre attention", taille=48, couleur=BLANC, police=POLICE_TITRE)
texte(s, 0.9, 3.65, 11.5, 0.8, "Des questions ?", taille=30, couleur=CYAN, police=POLICE_TITRE)
texte(s, 0.9, 5.3, 11.5, 0.8, "Code, notebooks, rapport et version technique de la présentation : dossier projet6_segmentation",
      taille=15, couleur=DISCRET, italique=True)
notes(s, "Merci de votre attention, je suis prêt pour vos questions. Si besoin, le lexique est accessible par le bouton "
         "en bas, et la version technique de la présentation contient tous les détails : choix des paramètres, mesures "
         "de qualité et de performance.")

# ============================================================================= 17. Lexique
s_lexique = nouvelle(section="lexique")
titre(s_lexique, "Lexique : les mots et abréviations", "Lexique", ORANGE)
LEXIQUE = [("IA", "Intelligence Artificielle : programmes qui apprennent à partir de données"),
           ("Non supervisé", "l'IA trouve les groupes seule, sans exemples donnés à l'avance"),
           ("Big Data", "données trop grosses pour un ordinateur classique"),
           ("Spark", "logiciel qui partage les calculs entre plusieurs processeurs ou machines"),
           ("MLlib", "boîte à outils d'IA de Spark (ML = Machine Learning)"),
           ("CA", "chiffre d'affaires : l'argent dépensé par les clients"),
           ("RFM", "Récence, Fréquence, Montant : les 3 indicateurs clés d'un client"),
           ("Normalisation", "mettre tous les indicateurs sur la même échelle"),
           ("PCA", "Analyse en Composantes Principales : résume beaucoup d'indicateurs en quelques-uns"),
           ("K-Means", "range les clients en K groupes autour de K centres"),
           ("DBSCAN", "regroupe les zones denses et signale les clients isolés"),
           ("eps / minPts", "réglages de DBSCAN : rayon du voisinage / nombre minimum de voisins"),
           ("Silhouette", "note de −1 à 1 : les groupes sont-ils bien séparés ?"),
           ("Coude", "méthode pour choisir K : là où la courbe s'aplatit"),
           ("ARI", "note de 0 à 1 : 1 = deux regroupements identiques"),
           ("KPI", "indicateur clé de performance (ex. : taux de réachat)"),
           ("Groupe témoin", "clients sans campagne, pour mesurer l'effet réel")]
for i, (m, d) in enumerate(LEXIQUE):
    x, y = 0.65 + (i // 9) * 6.1, 1.5 + (i % 9) * 0.6
    boite(s_lexique, x, y, 5.9, 0.53)
    texte(s_lexique, x + 0.2, y + 0.08, 1.75, 0.4, m, taille=14, couleur=ORANGE, gras=True)
    texte(s_lexique, x + 1.95, y + 0.06, 3.85, 0.45, d, taille=12, couleur=TEXTE)
notes(s_lexique, "Ce lexique explique toutes les abréviations utilisées. On peut y revenir à tout moment avec le "
                 "bouton Lexique en bas de chaque diapositive.")

# ============================================================================= navigation interactive
def bouton(s, x, libelle, cible, couleur):
    b = boite(s, x, 6.98, 1.45, 0.38, fond=CARTE, bord=couleur, rayon=0.5)
    tf = b.text_frame
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = libelle
    r.font.size, r.font.name, r.font.color.rgb = Pt(12), POLICE, couleur
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    b.click_action.target_slide = cible


for forme, cle in CARTES_SOMMAIRE:
    forme.click_action.target_slide = SECTIONS[cle]
for k, s in enumerate(DIAPOS):
    if k in (0, len(DIAPOS) - 2):          # titre et « Questions » : pas de barre de navigation
        continue
    if s is not s_sommaire:
        bouton(s, 0.65, "⌂  Sommaire", s_sommaire, CYAN)
    if s is not s_lexique:
        bouton(s, 2.25, "Lexique", s_lexique, ORANGE)
    texte(s, 12.0, 6.98, 0.7, 0.38, str(k + 1), taille=12, couleur=DISCRET, align=PP_ALIGN.RIGHT)
bouton(DIAPOS[-2], 0.9, "Lexique", s_lexique, ORANGE)

sortie = RACINE / "presentation" / "presentation.pptx"
prs.save(sortie)
print("Présentation écrite :", sortie, "—", len(prs.slides), "diapositives")

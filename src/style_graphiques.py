"""
style_graphiques.py — Charte graphique commune à toutes les figures du projet.

Règles appliquées partout :
  * une palette catégorielle FIXE (l'ordre des couleurs est toujours le même,
    un segment garde sa couleur d'une figure à l'autre) ;
  * un dégradé séquentiel mono-teinte (bleu) pour les intensités ;
  * une palette divergente bleu <-> rouge avec un gris neutre au centre
    (écarts à la moyenne, corrélations) ;
  * grille et axes discrets, titres et libellés en français, 150 dpi.
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

# Palette catégorielle (ordre validé pour la lisibilité daltonienne des paires adjacentes)
CATEGORIELLE = ["#257de0", "#f47230", "#00b894", "#f2a600",
                "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLEU, ORANGE, AQUA, JAUNE, MAGENTA, VERT, VIOLET, ROUGE = CATEGORIELLE

GRIS_TEXTE = "#666666"
GRIS_CLAIR = "#bdbdbd"
NOIR_TEXTE = "#191919"

# Dégradé séquentiel bleu (du clair au foncé) et divergent bleu - gris - rouge
SEQUENTIEL = LinearSegmentedColormap.from_list(
    "bleu_seq", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#0e3d7e"])
DIVERGENT = LinearSegmentedColormap.from_list(
    "bleu_rouge", ["#1757ac", "#6aabf1", "#efefef", "#f08a8b", "#b3262a"])


def appliquer_style():
    """Paramètres matplotlib communs (à appeler en début de notebook)."""
    mpl.rcParams.update({
        "figure.dpi": 100,
        "savefig.dpi": 150,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": GRIS_CLAIR,
        "axes.labelcolor": NOIR_TEXTE,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.prop_cycle": mpl.cycler(color=CATEGORIELLE),
        "grid.color": "#e6e6e6",
        "grid.linewidth": 0.8,
        "xtick.color": GRIS_TEXTE,
        "ytick.color": GRIS_TEXTE,
        "legend.frameon": False,
        "font.size": 10,
        "lines.linewidth": 2,
    })


def format_fr(decimales: int = 0):
    """Formateur d'axe : séparateur de milliers = espace, décimale = virgule."""
    def _f(x, _pos=None):
        s = f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")
        return s
    return FuncFormatter(_f)


def nombre_fr(x, decimales: int = 0) -> str:
    """Formate un nombre à la française pour les annotations (12 345,6)."""
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")


def titre_figure(fig, texte: str):
    """Titre général de figure (numéroté, aligné à gauche)."""
    fig.suptitle(texte, x=0.01, ha="left", fontsize=14, fontweight="bold", color=NOIR_TEXTE)

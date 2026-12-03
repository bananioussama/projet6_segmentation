"""
schemas.py — Figures explicatives (schémas) du rapport et de la présentation.

Ces figures ne contiennent aucun résultat chiffré : elles illustrent la démarche.
Exécution : python src/schemas.py   (génère les schémas dans figures/)
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # rendu sans fenêtre (fichier PNG uniquement)
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config_spark import sauver_figure

# Palette sobre et cohérente pour tous les schémas du projet
COULEURS = {
    "objectif": "#1f4e79",
    "questions": "#2e75b6",
    "variables": "#548235",
    "actions": "#c55a11",
    "kpi": "#595959",
}


def _boite(ax, x, y, l, h, couleur, titre, lignes, taille=10.5):
    """Dessine un bloc : bandeau de titre coloré + liste de lignes."""
    ax.add_patch(FancyBboxPatch((x, y), l, h, boxstyle="round,pad=0.01,rounding_size=0.015",
                                facecolor="white", edgecolor=couleur, linewidth=2))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.075), l, 0.075,
                                boxstyle="round,pad=0.01,rounding_size=0.015",
                                facecolor=couleur, edgecolor=couleur))
    ax.text(x + l / 2, y + h - 0.0375, titre, ha="center", va="center",
            color="white", fontsize=12.5, fontweight="bold")
    pas = (h - 0.11) / max(len(lignes), 1)
    for i, ligne in enumerate(lignes):
        gras = ligne.startswith("**")
        ax.text(x + 0.012, y + h - 0.105 - i * pas, ligne.strip("*"), ha="left", va="top",
                fontsize=taille, fontweight="bold" if gras else "normal", color="#222222")


def _fleche(ax, x1, x2, y):
    ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=22,
                                 linewidth=2, color="#7f7f7f"))


def fig01_cas_metier():
    """Fig. 01 — Du cas métier aux actions : la chaîne de raisonnement du projet."""
    fig, ax = plt.subplots(figsize=(19, 8.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    l, h, y = 0.21, 0.70, 0.20
    xs = [0.012, 0.262, 0.512, 0.762]

    _boite(ax, xs[0], y, l, h, COULEURS["objectif"], "1. Objectif business", [
        "**Augmenter la valeur client",
        "**sur 12 mois à budget constant",
        "",
        "**Trois leviers :",
        "• Fidélisation",
        "• Réactivation (anti-churn)",
        "• Montée en gamme",
        "",
        "**Compléments :",
        "• Accueil des nouveaux clients",
        "• Suivi des comptes atypiques",
    ])
    _boite(ax, xs[1], y, l, h, COULEURS["questions"], "2. Questions métier", [
        "Q1  Qui fait le chiffre d'affaires ?",
        "Q2  Qui est en train de partir ?",
        "Q3  Qui vient d'arriver ?",
        "Q4  Qui peut acheter davantage ?",
        "Q5  Qui est atypique (grossiste,",
        "       annulations) ?",
        "Q6  Combien de segments utiles ?",
        "Q7  Quel rythme d'achat par segment ?",
    ])
    _boite(ax, xs[2], y, l, h, COULEURS["variables"], "3. Variables client (Étape 4)", [
        "**Activité :",
        "   Recency, Ancienneté",
        "**Engagement :",
        "   Frequency, Délai entre achats",
        "**Valeur :",
        "   Monetary, Panier moyen, Quantité",
        "**Gamme :",
        "   Nb de produits distincts",
        "**Risque / contexte :",
        "   Taux d'annulation, Pays",
    ])
    _boite(ax, xs[3], y, l, h, COULEURS["actions"], "4. Segments → actions", [
        "(hypothèses à valider)",
        "Champions → programme VIP",
        "Fidèles → ventes croisées",
        "Nouveaux → parcours d'accueil",
        "À risque → réactivation ciblée",
        "Perdus → relance à bas coût",
        "Atypiques → chargé de comptes",
    ])
    for i in range(3):
        _fleche(ax, xs[i] + l + 0.003, xs[i + 1] - 0.003, y + h / 2)

    # Bandeau inférieur : les KPIs qui bouclent la démarche (mesure de l'effet)
    ax.add_patch(FancyBboxPatch((0.012, 0.03), 0.96, 0.11, boxstyle="round,pad=0.01,rounding_size=0.015",
                                facecolor="#f2f2f2", edgecolor=COULEURS["kpi"], linewidth=1.5))
    ax.text(0.492, 0.112, "5. KPIs de succès, mesurés par segment contre un groupe témoin",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color=COULEURS["kpi"])
    ax.text(0.492, 0.062,
            "Taux de réachat à 90 j  •  Taux de réactivation  •  Taux de churn  •  Panier moyen  •  "
            "Nb de références / client  •  CA incrémental  •  ROI  •  Taux de désinscription",
            ha="center", va="center", fontsize=11, color="#222222")

    ax.set_title("Figure 1 — Du cas métier aux actions marketing : chaîne de raisonnement du projet",
                 fontsize=15, fontweight="bold", pad=12)
    sauver_figure(fig, "fig01_cas_metier.png")
    plt.close(fig)


def fig00_pipeline_global():
    """Fig. 0 — Vue d'ensemble du pipeline : des données brutes aux recommandations."""
    fig, ax = plt.subplots(figsize=(19, 7.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    etapes = [
        ("Données brutes", ["Online Retail II (UCI)", "2 feuilles Excel", "1 067 371 lignes", "→ CSV → Parquet"], "#595959", "Étapes 0-2"),
        ("Nettoyage", ["fusion des feuilles", "6 règles mesurées", "appariement des", "annulations"], "#1f4e79", "Étape 3"),
        ("Variables client", ["groupBy(Customer ID)", "10 variables, 8 retenues", "log1p, winsorisation", "StandardScaler"], "#548235", "Étape 4"),
        ("Réduction PCA", ["8 → 4 composantes", "88,5 % de variance", "redondance isolée", "(CP8)"], "#2e75b6", "Étape 5"),
        ("Clustering", ["K-Means MLlib (k = 5)", "DBSCAN exact", "DBSCAN distribué", "(grille + Union-Find)"], "#c55a11", "Étapes 6 et 8"),
        ("Évaluation", ["silhouette, DB, CH", "stabilité (ARI)", "passage à l'échelle", ""], "#7030a0", "Étapes 9-10"),
        ("Décision métier", ["5 segments nommés", "345 comptes atypiques", "plan d'action", "priorisé"], "#c00000", "Étapes 7 et 11"),
    ]
    n = len(etapes)
    largeur, ecart = 0.125, (1 - 0.01 - len(etapes) * 0.125) / (len(etapes) - 1)
    for i, (titre, lignes, couleur, etape) in enumerate(etapes):
        x = 0.005 + i * (largeur + ecart)
        ax.add_patch(FancyBboxPatch((x, 0.22), largeur, 0.56, boxstyle="round,pad=0.005,rounding_size=0.015",
                                    facecolor="white", edgecolor=couleur, linewidth=2.2))
        ax.add_patch(FancyBboxPatch((x, 0.68), largeur, 0.10, boxstyle="round,pad=0.005,rounding_size=0.015",
                                    facecolor=couleur, edgecolor=couleur))
        ax.text(x + largeur / 2, 0.73, titre, ha="center", va="center", color="white", fontsize=12.5, fontweight="bold")
        for k, l in enumerate(lignes):
            ax.text(x + largeur / 2, 0.60 - k * 0.085, l, ha="center", va="center", fontsize=10.5, color="#222222")
        ax.text(x + largeur / 2, 0.15, etape, ha="center", va="center", fontsize=10.5, color=couleur, fontweight="bold")
        if i < n - 1:
            _fleche(ax, x + largeur + 0.002, x + largeur + ecart - 0.002, 0.50)
    ax.text(0.5, 0.90, "Spark (PySpark 3.5, local[*]) : Parquet, groupBy, Pipeline ML, PCA, KMeans, applyInPandas",
            ha="center", fontsize=12, color="#595959", style="italic")
    ax.set_title("Figure 0 — Pipeline global du projet : des transactions brutes aux recommandations marketing",
                 fontsize=15, fontweight="bold", pad=6)
    sauver_figure(fig, "fig00_pipeline_global.png")
    plt.close(fig)


def _nuages(graine=42):
    """Données FICTIVES (3 nuages de points) servant uniquement à illustrer les algorithmes."""
    import numpy as np
    rng = np.random.default_rng(graine)
    centres = np.array([[2.0, 2.0], [7.0, 3.0], [4.5, 7.5]])
    return np.vstack([rng.normal(c, 0.9, size=(40, 2)) for c in centres]), rng


def fig35_kmeans_explication():
    """Fig. 35 — K-Means expliqué en 4 étapes, sur des données fictives."""
    import numpy as np
    X, rng = _nuages()
    couleurs = ["#257de0", "#f47230", "#00b894"]
    centres = np.array([[1.0, 8.0], [3.0, 1.0], [8.5, 8.5]])          # départ volontairement mal placé
    etats = [("1. Les clients", None, None), ("2. On place K = 3 centres au hasard", None, centres.copy())]
    lab = np.argmin(((X[:, None, :] - centres[None]) ** 2).sum(-1), axis=1)
    etats.append(("3. Chaque client rejoint\nle centre le plus proche", lab.copy(), centres.copy()))
    for _ in range(20):                                               # itérations de Lloyd jusqu'à stabilité
        centres = np.array([X[lab == j].mean(axis=0) for j in range(3)])
        nouveau = np.argmin(((X[:, None, :] - centres[None]) ** 2).sum(-1), axis=1)
        if (nouveau == lab).all():
            break
        lab = nouveau
    etats.append(("4. Les centres vont au milieu de leur groupe ;\non répète jusqu'à ce que plus rien ne bouge", lab, centres))

    fig, axes = plt.subplots(1, 4, figsize=(20, 5.6))
    for ax, (titre, l, c) in zip(axes, etats):
        if l is None:
            ax.scatter(X[:, 0], X[:, 1], s=28, color="#9e9e9e", alpha=0.8)
        else:
            for j in range(3):
                ax.scatter(X[l == j, 0], X[l == j, 1], s=28, color=couleurs[j], alpha=0.85)
        if c is not None:
            ax.scatter(c[:, 0], c[:, 1], marker="*", s=650, color=couleurs, edgecolor="#191919", linewidth=1.5, zorder=5)
        ax.set_title(titre, fontsize=13.5, fontweight="bold", loc="left")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlim(-1.5, 10.5)
        ax.set_ylim(-1.5, 10.5)
        for s in ax.spines.values():
            s.set_color("#cccccc")
    fig.suptitle("Figure 35 — K-Means en 4 étapes (données fictives, K = 3 ; étoiles = centres des groupes)",
                 x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.tight_layout()
    sauver_figure(fig, "fig35_kmeans_explication.png")
    plt.close(fig)


def fig36_dbscan_explication():
    """Fig. 36 — DBSCAN expliqué : point cœur, point frontière, bruit (données fictives)."""
    import numpy as np
    from matplotlib.patches import Circle
    from sklearn.cluster import DBSCAN
    X, rng = _nuages(7)
    X = np.vstack([X, rng.uniform([-1, -1], [10, 10], size=(14, 2))])  # quelques clients isolés
    eps, min_pts = 0.9, 5
    m = DBSCAN(eps=eps, min_samples=min_pts).fit(X)
    lab = m.labels_
    coeur = np.zeros(len(X), bool)
    coeur[m.core_sample_indices_] = True
    couleurs = ["#257de0", "#f47230", "#00b894", "#6a4ce2", "#f2a600"]

    fig, axes = plt.subplots(1, 2, figsize=(18, 7.2))
    ax = axes[0]
    ax.scatter(X[:, 0], X[:, 1], s=26, color="#bdbdbd")
    voisins = (((X[:, None, :] - X[None]) ** 2).sum(-1) <= eps ** 2).sum(1)
    i_c = int(np.where(coeur)[0][np.argmax(voisins[coeur])])            # le point cœur le plus entouré
    frontiere = np.where((lab >= 0) & ~coeur)[0]
    i_f = int(frontiere[0]) if len(frontiere) else i_c
    i_b = int(np.where(lab == -1)[0][0])
    for i, couleur, nom in [(i_c, "#008a17", "point CŒUR : au moins 5 voisins dans le cercle"),
                            (i_f, "#f2a600", "point FRONTIÈRE : peu de voisins, mais proche d'un cœur"),
                            (i_b, "#ec4647", "BRUIT : isolé, client atypique")]:
        ax.add_patch(Circle(X[i], eps, fill=False, color=couleur, linewidth=2.2, linestyle="--"))
        ax.scatter(*X[i], s=180, color=couleur, edgecolor="#191919", zorder=5, label=nom)
    ax.annotate("rayon eps", xy=(X[i_c][0] + eps, X[i_c][1]), xytext=(X[i_c][0] + eps + 1.0, X[i_c][1] + 1.2),
                arrowprops=dict(arrowstyle="->", color="#191919"), fontsize=12)
    ax.legend(loc="upper left", fontsize=11.5, frameon=True)
    ax.set_title("(a) Les 3 types de points (minPts = 5 voisins)", fontsize=14, fontweight="bold", loc="left")
    ax = axes[1]
    for j in range(lab.max() + 1):
        ax.scatter(X[lab == j, 0], X[lab == j, 1], s=30, color=couleurs[j % len(couleurs)], label=f"groupe dense {j + 1}")
    ax.scatter(X[lab == -1, 0], X[lab == -1, 1], s=70, color="#ec4647", marker="x", linewidth=2.2, label="bruit (atypiques)")
    ax.legend(loc="upper left", fontsize=11.5, frameon=True)
    ax.set_title("(b) Résultat : des groupes denses + les clients isolés", fontsize=14, fontweight="bold", loc="left")
    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")
        ax.set_xlim(-1.5, 10.5)
        ax.set_ylim(-1.5, 10.5)
        for s in ax.spines.values():
            s.set_color("#cccccc")
    fig.suptitle("Figure 36 — DBSCAN : regrouper les zones denses et repérer les points isolés (données fictives)",
                 x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.tight_layout()
    sauver_figure(fig, "fig36_dbscan_explication.png")
    plt.close(fig)


if __name__ == "__main__":
    fig00_pipeline_global()
    fig01_cas_metier()
    fig35_kmeans_explication()
    fig36_dbscan_explication()

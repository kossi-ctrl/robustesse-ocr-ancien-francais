"""
courbe_apprentissage.py
Trace la courbe d'apprentissage des modèles Pie à partir des journaux de Kaggle :
l'exactitude sur le corpus de développement après chaque époque.

Le programme lit, dans chaque journal, le tableau « ## lemma » ou « ## POS »
affiché après chaque époque, et garde la ligne « all » (tous les mots).
Il repère aussi la meilleure époque, celle que Pie a gardée
(« Loading best model (epoch N) »).

Journaux attendus (copiés depuis Kaggle) :
    logs/kaggle-lemme.txt   (version 2 du notebook)
    logs/kaggle-pos.txt     (version 4 du notebook) - facultatif

Utilisation (depuis ~/Desktop/projet-tal) :
    python scripts/courbe_apprentissage.py
Résultat : figures/courbe-apprentissage.pdf (+ .png)
"""

import re
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

VIOLET = "#6a4ce2"   # lemme (même couleur que dans les autres figures)
JAUNE = "#f2a600"    # POS
GRIS_CLAIR = "#e6e6e6"
TEXTE = "#191919"
TEXTE_2 = "#666666"

JOURNAUX = [   # (journal, nom, couleur, position de l'étiquette de la meilleure époque)
    ("logs/kaggle-lemme.txt", "Lemmatisation", VIOLET, (62, 88)),
    ("logs/kaggle-pos.txt", "Étiquetage (POS)", JAUNE, (44, 80)),
]

plt.rcParams.update({
    "font.family": "serif", "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": TEXTE_2, "xtick.color": TEXTE_2, "ytick.color": TEXTE_2,
    "legend.frameon": False, "pdf.fonttype": 42,
})


def virgule(x, _pos=None):
    return f"{x:g}".replace(".", ",")


def lire_journal(chemin):
    """Renvoie (liste des exactitudes par époque, meilleure époque)."""
    exactitudes, meilleure = [], None
    dans_tableau = False
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            m = re.search(r"Loading best model \(epoch (\d+)\)", ligne)
            if m:
                meilleure = int(m.group(1))
            if "Early stopping" in ligne or "Finished training" in ligne:
                break               # la suite = évaluations finales, pas des époques
            if re.search(r"## (lemma|POS)\s*$", ligne):
                dans_tableau = True
                continue
            m = re.search(r"\|\s*all\s*\|\s*([0-9.]+)", ligne)
            if m and dans_tableau:
                exactitudes.append(100 * float(m.group(1)))
                dans_tableau = False
    # « Loading best model » se trouve après « Early stopping » : on relit la fin
    if meilleure is None:
        texte = Path(chemin).read_text(encoding="utf-8", errors="replace")
        m = re.search(r"Loading best model \(epoch (\d+)\)", texte)
        meilleure = int(m.group(1)) if m else None
    return exactitudes, meilleure


fig, ax = plt.subplots(figsize=(7, 4))
for chemin, nom, couleur, pos_etiquette in JOURNAUX:
    if not Path(chemin).exists():
        print(f"  (journal absent : {chemin}, courbe ignorée)")
        continue
    exactitudes, meilleure = lire_journal(chemin)
    epoques = list(range(1, len(exactitudes) + 1))
    print(f"{nom} : {len(exactitudes)} époques, meilleure époque {meilleure}, "
          f"exactitude finale {exactitudes[-1]:.2f} %")

    ax.plot(epoques, exactitudes, color=couleur, linewidth=2, label=nom)
    if meilleure:
        y = exactitudes[meilleure - 1]
        ax.plot([meilleure], [y], marker="o", markersize=8, color=couleur,
                markeredgecolor="white", markeredgewidth=1.5, zorder=3)
        ax.annotate(f"{nom}\nmeilleure époque : {meilleure}\n({virgule(round(y, 2))} %)",
                    (meilleure, y), xytext=pos_etiquette, textcoords="data",
                    ha="center", fontsize=9.5, color=TEXTE,
                    arrowprops=dict(arrowstyle="-", color=couleur, linewidth=1.2))

ax.set_xlabel("Époque d'entraînement")
ax.set_ylabel("Exactitude sur le développement (%)")
ax.yaxis.set_major_formatter(FuncFormatter(virgule))
ax.set_ylim(55, 100)
ax.yaxis.grid(True, color=GRIS_CLAIR)
ax.set_axisbelow(True)
ax.legend(loc="lower left", bbox_to_anchor=(0.12, 0.02))

Path("figures").mkdir(exist_ok=True)
for ext in ("pdf", "png"):
    fig.savefig(f"figures/courbe-apprentissage.{ext}", bbox_inches="tight", dpi=200)
print("  -> figures/courbe-apprentissage.pdf (+ .png)")

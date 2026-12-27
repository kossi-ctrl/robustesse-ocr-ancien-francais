"""
tracer_types.py
Rassemble les résultats de l'expérience « un type de bruit à la fois »
et trace deux figures, avec la lemmatisation et l'étiquetage (POS).

Deux figures, chacune avec la lemmatisation à gauche et l'étiquetage à droite :
  - types-courbes : l'exactitude de Pie selon le CER, une courbe par type de bruit,
    plus « tous les bruits » et les erreurs mesurées sur de vrais OCR ;
  - types-10 : à 10 % de CER, Pie comparé à la méthode traditionnelle
    (dictionnaire pour le lemme, CRF pour le POS), pour chaque type de bruit.

Fichiers lus :
  resultats/types/fro-v1-{lemma,pos}-test-<type>-cer<niveau>.txt   (pie eval, evaluer_types.sh)
  resultats/fro-v1-{lemma,pos}-test-reel-cer<niveau>.txt          (pie eval, evaluer_bruit.sh)
  resultats/dictionnaire.csv et resultats/crf.csv

Utilisation (depuis le dossier du projet) :
    python scripts/tracer_types.py
Résultats :
    resultats/types/synthese-types.csv
    figures/types-courbes.pdf (+ .png) et figures/types-10.pdf (+ .png)
"""

import csv
import re
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ---------------------------------------------------------------
# Réglages
# ---------------------------------------------------------------
NIVEAUX = [("cer01", 1), ("cer025", 2.5), ("cer05", 5), ("cer10", 10)]
PROPRE = {"lemma": 97.54, "pos": 97.43}                 # Pie sur le test propre
PROPRE_TRAD = {"lemma": 90.00, "pos": 96.50}            # dictionnaire / CRF sur le test propre

# (clé, nom affiché, couleur, marqueur, style de trait)
SERIES = [
    ("reel",         "Erreurs mesurées (vrais OCR)", "#257de0", "o", "-"),
    ("remplacement", "Remplacement",                 "#f47230", "s", "-"),
    ("suppression",  "Suppression",                  "#00b894", "v", "-"),
    ("ajout",        "Ajout",                        "#f2a600", "^", "-"),
    ("accents",      "Accents",                      "#ee7fac", "D", "-"),
    ("ressemblance", "Lettres qui se ressemblent",   "#008a17", "P", "-"),
    ("majuscules",   "Majuscules",                   "#6a4ce2", "X", "-"),
    ("tous",         "Tous les bruits",              "#191919", "o", "--"),
]
TACHES = [
    ("lemma", "Lemmatisation", "Dictionnaire", "dictionnaire.csv"),
    ("pos", "Étiquetage (POS)", "CRF", "crf.csv"),
]

GRIS_CLAIR = "#e6e6e6"
TEXTE = "#191919"
TEXTE_2 = "#666666"
plt.rcParams.update({
    "font.family": "serif", "font.size": 11,
    "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": TEXTE_2, "xtick.color": TEXTE_2, "ytick.color": TEXTE_2,
    "legend.frameon": False, "pdf.fonttype": 42,
})


def virgule(x, _pos=None):
    return f"{x:g}".replace(".", ",")


def lire_pie(chemin):
    """Exactitude sur tous les mots (ligne « all », colonne accuracy), en %."""
    for ligne in Path(chemin).read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*all\s*\|\s*([0-9.]+)", ligne)
        if m:
            return 100 * float(m.group(1))
    raise ValueError(f"Pas de ligne « all » dans {chemin}")


def chemin_pie(tache, cle, niveau):
    if cle == "reel":
        return Path(f"resultats/fro-v1-{tache}-test-reel-{niveau}.txt")
    return Path(f"resultats/types/fro-v1-{tache}-test-{cle}-{niveau}.txt")


def lire_csv_trad(nom_fichier):
    """{nom du fichier de test: exactitude sur tous les mots}"""
    with open(Path("resultats") / nom_fichier, encoding="utf-8") as f:
        return {l["fichier"]: float(l["tous"]) for l in csv.DictReader(f)}


# ---------------------------------------------------------------
# 1. Lecture de tous les résultats
# ---------------------------------------------------------------
resultats = {}          # (tache, methode, cle) -> [valeurs aux CER 0, 1, 2.5, 5, 10]
lignes_csv = []
for tache, _, nom_trad, fichier_trad in TACHES:
    trad = lire_csv_trad(fichier_trad)
    for cle, nom, *_ in SERIES:
        pie = [PROPRE[tache]] + [lire_pie(chemin_pie(tache, cle, n)) for n, _ in NIVEAUX]
        nom_test = "test-reel" if cle == "reel" else f"test-{cle}"
        tr = [PROPRE_TRAD[tache]] + [trad[f"{nom_test}-{n}"] for n, _ in NIVEAUX]
        resultats[(tache, "pie", cle)] = pie
        resultats[(tache, "trad", cle)] = tr
        for methode, valeurs in (("Pie", pie), (nom_trad, tr)):
            lignes_csv.append([tache, methode, nom] + [round(v, 2) for v in valeurs])

Path("resultats/types").mkdir(parents=True, exist_ok=True)
with open("resultats/types/synthese-types.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["tache", "methode", "bruit", "cer0", "cer1", "cer2.5", "cer5", "cer10"])
    w.writerows(lignes_csv)

print("Exactitude à 10 % de CER (perte par rapport au texte propre) :")
for tache, nom_tache, nom_trad, *_ in TACHES:
    print(f"\n{nom_tache}")
    for cle, nom, *_ in SERIES:
        p, t = resultats[(tache, "pie", cle)], resultats[(tache, "trad", cle)]
        print(f"  {nom:30s} Pie {p[-1]:6.2f} ({p[-1] - p[0]:+6.2f})   "
              f"{nom_trad} {t[-1]:6.2f} ({t[-1] - t[0]:+6.2f})")

# ---------------------------------------------------------------
# 2. Figures
#   figures/types-courbes.pdf : Pie selon le CER, lemme à gauche, POS à droite
#   figures/types-10.pdf      : à 10 % de CER, Pie et la méthode traditionnelle
# ---------------------------------------------------------------
CER = [0] + [c for _, c in NIVEAUX]
Path("figures").mkdir(exist_ok=True)


def enregistrer(fig, nom):
    for ext in ("pdf", "png"):
        fig.savefig(f"figures/{nom}.{ext}", bbox_inches="tight", dpi=200)
    plt.close(fig)
    print(f"  -> figures/{nom}.pdf (+ .png)")


# --- Figure 1 : les courbes ---
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, (tache, nom_tache, *_) in zip(axes, TACHES):
    for cle, nom, couleur, marqueur, trait in SERIES:
        epais = 2.6 if cle in ("reel", "tous") else 1.8
        ax.plot(CER, resultats[(tache, "pie", cle)], color=couleur, marker=marqueur,
                markersize=6, linewidth=epais, linestyle=trait, label=nom)
    ax.set_title(nom_tache, loc="left")
    ax.set_xlabel("Taux d'erreur par caractère, CER (%)")
    ax.set_xticks(CER)
    ax.xaxis.set_major_formatter(FuncFormatter(virgule))
    ax.yaxis.set_major_formatter(FuncFormatter(virgule))
    ax.yaxis.grid(True, color=GRIS_CLAIR)
    ax.set_axisbelow(True)
axes[0].set_ylabel("Exactitude de Pie (%)")
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4,
           fontsize=9.5, bbox_to_anchor=(0.5, -0.1))
fig.tight_layout(rect=(0, 0.06, 1, 1))
enregistrer(fig, "types-courbes")

# --- Figure 2 : à 10 %, Pie (couleur) et méthode traditionnelle (gris) ---
fig, axes = plt.subplots(1, 2, figsize=(11, 4.0), sharey=True)
noms = [nom for _, nom, *_ in SERIES][::-1]
couleurs = [coul for _, _, coul, *_ in SERIES][::-1]
y = list(range(len(noms)))
h = 0.38
for ax, (tache, nom_tache, nom_trad, *_) in zip(axes, TACHES):
    pie10 = [resultats[(tache, "pie", c)][-1] for c, *_ in SERIES][::-1]
    trad10 = [resultats[(tache, "trad", c)][-1] for c, *_ in SERIES][::-1]
    b1 = ax.barh([i + h / 2 for i in y], pie10, height=h, color=couleurs)
    b2 = ax.barh([i - h / 2 for i in y], trad10, height=h, color="#9e9e9e")
    for barres in (b1, b2):
        for b in barres:
            ax.text(b.get_width() + 0.5, b.get_y() + b.get_height() / 2,
                    virgule(round(b.get_width(), 1)), va="center", fontsize=8, color=TEXTE)
    ax.set_title(f"{nom_tache.split(' (')[0]} : Pie et {nom_trad.lower()} (gris)", loc="left", fontsize=11)
    ax.set_xlim(60, 102)
    ax.set_xlabel("Exactitude à 10 % de CER (%)")
    ax.xaxis.grid(True, color=GRIS_CLAIR)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
axes[0].set_yticks(y)
axes[0].set_yticklabels(noms, color=TEXTE)
fig.tight_layout()
enregistrer(fig, "types-10")

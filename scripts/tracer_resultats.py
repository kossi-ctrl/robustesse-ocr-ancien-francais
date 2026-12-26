# tracer_resultats.py
# Trace l'exactitude des modèles fro-v1 selon le CER, pour les méthodes A et C.

import csv
from pathlib import Path
from matplotlib.ticker import FuncFormatter

import matplotlib.pyplot as plt

CHEMIN_SYNTHESE = Path("resultats/synthese.csv")
DOSSIER_FIGURES = Path("figures")

TITRES = {"lemma": "Lemmatisation", "pos": "Étiquetage morphosyntaxique (POS)"}
METHODES = {
    "uniforme": ("Bruit uniforme (A)", "o", "--"),
    "reel": ("Erreurs mesurées (C)", "s", "-"),
}

# Lecture du tableau de synthèse
lignes = []
with open(CHEMIN_SYNTHESE, encoding="utf-8") as fichier:
    for ligne in csv.DictReader(fichier):
        ligne["cer"] = float(ligne["cer"])
        ligne["exactitude_tous"] = float(ligne["exactitude_tous"])
        lignes.append(ligne)


def points(tache, methode):
    """Points (CER, exactitude) d'une méthode, avec le point de départ du texte propre."""
    depart = [l for l in lignes if l["tache"] == tache and l["methode"] == "propre"]
    autres = [l for l in lignes if l["tache"] == tache and l["methode"] == methode]
    tous = sorted(depart + autres, key=lambda l: l["cer"])
    return [l["cer"] for l in tous], [l["exactitude_tous"] for l in tous]


# Figure : deux panneaux côte à côte, avec le même axe vertical
figure, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)

for axe, tache in zip(axes, ["lemma", "pos"]):
    for methode, (etiquette, marqueur, trait) in METHODES.items():
        x, y = points(tache, methode)
        axe.plot(x, y, marker=marqueur, linestyle=trait, label=etiquette)

    axe.set_title(TITRES[tache])
    axe.set_xlabel("CER (taux d'erreur par lettre, %)")
    axe.set_xticks([0, 1, 2.5, 5, 10])
    axe.set_xticklabels(["0", "1", "2,5", "5", "10"])
    axe.grid(alpha=0.3)

axes[0].set_ylabel("Exactitude (%)")
axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
axes[0].legend()
figure.tight_layout()

DOSSIER_FIGURES.mkdir(exist_ok=True)
figure.savefig(DOSSIER_FIGURES / "exactitude-cer.pdf")
figure.savefig(DOSSIER_FIGURES / "exactitude-cer.png", dpi=200)
print("Figures enregistrées dans", DOSSIER_FIGURES)
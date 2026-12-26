# synthese_resultats.py
# Rassemble les scores de pie eval (méthodes A et C) dans un seul fichier CSV.

import csv
from pathlib import Path

DOSSIER_RESULTATS = Path("resultats")
CHEMIN_SORTIE = DOSSIER_RESULTATS / "synthese.csv"

# (méthode, nom du fichier de test, CER visé en %)
FICHIERS = [
    ("propre", "test-propre", 0.0),
    ("uniforme", "test-uniforme-cer01", 1.0),
    ("uniforme", "test-uniforme-cer025", 2.5),
    ("uniforme", "test-uniforme-cer05", 5.0),
    ("uniforme", "test-uniforme-cer10", 10.0),
    ("reel", "test-reel-cer01", 1.0),
    ("reel", "test-reel-cer025", 2.5),
    ("reel", "test-reel-cer05", 5.0),
    ("reel", "test-reel-cer10", 10.0),
]
TACHES = ["lemma", "pos"]
CATEGORIES = ["all", "known-tokens", "unknown-tokens", "ambiguous-tokens"]


def lire_scores(chemin):
    """Lit le tableau markdown de pie eval et renvoie {catégorie: (exactitude, nombre de mots)}."""
    scores = {}
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in fichier:
            if not ligne.startswith("|"):
                continue
            cellules = [c.strip() for c in ligne.strip().strip("|").split("|")]
            if cellules[0] in CATEGORIES:
                scores[cellules[0]] = (float(cellules[1]), int(cellules[-1]))
    return scores


# ---------- Programme principal ----------
lignes = []

for tache in TACHES:
    for methode, nom, cer in FICHIERS:
        chemin = DOSSIER_RESULTATS / f"fro-v1-{tache}-{nom}.txt"
        if not chemin.exists():
            print(f"Fichier manquant : {chemin}")
            continue

        scores = lire_scores(chemin)
        lignes.append({
            "tache": tache,
            "methode": methode,
            "cer": cer,
            "exactitude_tous": round(100 * scores["all"][0], 2),
            "exactitude_connus": round(100 * scores["known-tokens"][0], 2),
            "exactitude_inconnus": round(100 * scores["unknown-tokens"][0], 2),
            "nb_inconnus": scores["unknown-tokens"][1],
            "exactitude_ambigus": round(100 * scores["ambiguous-tokens"][0], 2),
        })

with open(CHEMIN_SORTIE, "w", encoding="utf-8", newline="") as sortie:
    ecrivain = csv.DictWriter(sortie, fieldnames=lignes[0].keys())
    ecrivain.writeheader()
    ecrivain.writerows(lignes)

for ligne in lignes:
    print(f"{ligne['tache']:6} {ligne['methode']:9} CER {ligne['cer']:4} % : "
          f"tous {ligne['exactitude_tous']:6.2f} | "
          f"connus {ligne['exactitude_connus']:6.2f} | "
          f"inconnus {ligne['exactitude_inconnus']:6.2f} "
          f"({ligne['nb_inconnus']} mots)")

print(f"\nTableau enregistré dans {CHEMIN_SORTIE}")
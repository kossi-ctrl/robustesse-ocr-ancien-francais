"""
dictionnaire_lemmes.py
Méthode traditionnelle pour la lemmatisation : un DICTIONNAIRE.

Principe :
  1. On lit le corpus d'entraînement et on compte, pour chaque forme,
     quels lemmes elle reçoit (ex. « fu » -> estre 950 fois).
  2. Pour lemmatiser un mot du test, on donne le lemme le plus fréquent
     de cette forme.
  3. Si la forme n'a jamais été vue, on essaie en minuscules ;
     sinon on recopie le mot tel quel (en minuscules).

On évalue sur le test propre et sur tous les fichiers abîmés
(fro-v1-data/bruit/ et fro-v1-data/bruit-types/), avec les mêmes catégories que Pie :
  - tous les mots ;
  - mots connus   = forme présente dans l'entraînement ;
  - mots inconnus = forme absente de l'entraînement.

Utilisation (depuis ~/Desktop/projet-tal) :
    python scripts/dictionnaire_lemmes.py
Résultat : resultats/dictionnaire.csv
"""

import csv
import glob
from collections import Counter, defaultdict
from pathlib import Path

ENTRAINEMENT = "fro-v1-data/train.tsv"
TESTS = (["fro-v1-data/test.tsv"]
         + sorted(glob.glob("fro-v1-data/bruit/test-*.tsv"))          # méthodes A et C
         + sorted(glob.glob("fro-v1-data/bruit-types/test-*.tsv")))   # un type de bruit à la fois
SORTIE = Path("resultats/dictionnaire.csv")


def lire_tsv(chemin):
    """Renvoie la liste des (forme, lemme) d'un fichier TSV de Pie.
    La première ligne contient les noms des colonnes (token, lemma, POS...)."""
    paires = []
    with open(chemin, encoding="utf-8") as f:
        entete = f.readline().rstrip("\n").split("\t")
        col_forme = entete.index("token")
        col_lemme = entete.index("lemma")
        for ligne in f:
            ligne = ligne.rstrip("\n")
            if not ligne:            # ligne vide = fin de phrase
                continue
            cases = ligne.split("\t")
            paires.append((cases[col_forme], cases[col_lemme]))
    return paires


# ---------------------------------------------------------------
# 1. Construction du dictionnaire sur l'entraînement
# ---------------------------------------------------------------
print("Lecture de l'entraînement...")
comptes = defaultdict(Counter)            # forme exacte -> Counter de lemmes
comptes_min = defaultdict(Counter)        # forme en minuscules -> Counter de lemmes
for forme, lemme in lire_tsv(ENTRAINEMENT):
    comptes[forme][lemme] += 1
    comptes_min[forme.lower()][lemme] += 1

dictionnaire = {f: c.most_common(1)[0][0] for f, c in comptes.items()}
dictionnaire_min = {f: c.most_common(1)[0][0] for f, c in comptes_min.items()}
print(f"  {len(dictionnaire)} formes différentes dans le dictionnaire")


def lemmatiser(forme):
    if forme in dictionnaire:
        return dictionnaire[forme]
    if forme.lower() in dictionnaire_min:
        return dictionnaire_min[forme.lower()]
    return forme.lower()                  # mot inconnu : on le recopie


# ---------------------------------------------------------------
# 2. Évaluation sur chaque fichier de test
# ---------------------------------------------------------------
def pourcentage(bons, total):
    return round(100 * bons / total, 2) if total else 0.0


SORTIE.parent.mkdir(exist_ok=True)
with open(SORTIE, "w", newline="", encoding="utf-8") as f_out:
    ecrivain = csv.writer(f_out)
    ecrivain.writerow(["fichier", "tous", "connus", "inconnus", "nb_inconnus"])

    for chemin in TESTS:
        bons = total = 0
        bons_connus = total_connus = 0
        bons_inconnus = total_inconnus = 0

        for forme, lemme_correct in lire_tsv(chemin):
            juste = lemmatiser(forme) == lemme_correct
            total += 1
            bons += juste
            if forme in dictionnaire:     # même définition que Pie : forme vue à l'entraînement
                total_connus += 1
                bons_connus += juste
            else:
                total_inconnus += 1
                bons_inconnus += juste

        nom = Path(chemin).stem
        ligne = [nom, pourcentage(bons, total), pourcentage(bons_connus, total_connus),
                 pourcentage(bons_inconnus, total_inconnus), total_inconnus]
        ecrivain.writerow(ligne)
        print(f"{nom:28s} tous {ligne[1]:6.2f}  connus {ligne[2]:6.2f}  "
              f"inconnus {ligne[3]:6.2f}  ({total_inconnus} inconnus)")

print(f"\nRésultats enregistrés dans {SORTIE}")

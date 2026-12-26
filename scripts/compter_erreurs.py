# compter_erreurs.py
# Compte les erreurs d'OCR sur les lettres (remplacements, suppressions, ajouts)
# à partir d'un ou plusieurs fichiers de paires corpus / OCR.
# Usage : python scripts/compter_erreurs.py sortie.csv paires1.tsv [paires2.tsv ...]

import csv
import sys
from collections import Counter
import unicodedata

chemin_sortie = sys.argv[1]
chemins_paires = sys.argv[2:]


def garder_lettres(texte):
    """Normalise l'encodage (NFC), puis garde seulement les lettres."""
    texte = unicodedata.normalize("NFC", texte)
    return "".join(c for c in texte if c.isalpha())

def operations(a, b):
    """Liste des erreurs pour passer de a (corpus) à b (OCR) : distance d'édition + retour en arrière."""
    n, m = len(a), len(b)

    # 1. Remplir le tableau des coûts
    tableau = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        tableau[i][0] = i
    for j in range(m + 1):
        tableau[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cout = 0 if a[i - 1] == b[j - 1] else 1
            tableau[i][j] = min(
                tableau[i - 1][j] + 1,          # suppression
                tableau[i][j - 1] + 1,          # ajout
                tableau[i - 1][j - 1] + cout,   # remplacement ou identique
            )

    # 2. Remonter depuis la fin pour retrouver chaque opération
    erreurs = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and a[i - 1] == b[j - 1] and tableau[i][j] == tableau[i - 1][j - 1]:
            i, j = i - 1, j - 1                                   # lettres identiques
        elif i > 0 and j > 0 and tableau[i][j] == tableau[i - 1][j - 1] + 1:
            erreurs.append(("remplacement", a[i - 1], b[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and tableau[i][j] == tableau[i - 1][j] + 1:
            erreurs.append(("suppression", a[i - 1], ""))
            i -= 1
        else:
            erreurs.append(("ajout", "", b[j - 1]))
            j -= 1

    return erreurs


# ---------- Programme principal ----------
compteur = Counter()
nb_lettres = 0
nb_vers = 0

for chemin in chemins_paires:
    with open(chemin, encoding="utf-8") as fichier:
        lecteur = csv.DictReader(fichier, delimiter="\t")
        for ligne in lecteur:
            corpus = garder_lettres(ligne["corpus"])
            ocr = garder_lettres(ligne["ocr"])
            nb_lettres += len(corpus)
            nb_vers += 1
            for erreur in operations(corpus, ocr):
                compteur[erreur] += 1

nb_erreurs = sum(compteur.values())
print(f"Vers : {nb_vers} | lettres : {nb_lettres} | erreurs : {nb_erreurs}")
print(f"CER de l'OCR (lettres) : {100 * nb_erreurs / nb_lettres:.2f} %\n")

par_type = Counter()
for (type_erreur, _, _), nombre in compteur.items():
    par_type[type_erreur] += nombre
print("Par type :", dict(par_type), "\n")

print("Erreurs trouvées (de la plus fréquente à la plus rare) :")
for (type_erreur, source, cible), nombre in compteur.most_common():
    print(f"  {type_erreur:13} '{source}' -> '{cible}' : {nombre}")

with open(chemin_sortie, "w", encoding="utf-8", newline="") as sortie:
    ecrivain = csv.writer(sortie)
    ecrivain.writerow(["type", "source", "cible", "nombre"])
    for (type_erreur, source, cible), nombre in compteur.most_common():
        ecrivain.writerow([type_erreur, source, cible, nombre])

print(f"\nTable de confusions enregistrée dans {chemin_sortie}")
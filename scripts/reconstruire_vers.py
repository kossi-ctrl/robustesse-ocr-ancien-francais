# reconstruire_vers.py
# Recolle les mots du corpus pour retrouver un vers par ligne.
# Usage : python scripts/reconstruire_vers.py corpus.tsv Auteur sortie.txt

import re
import sys

chemin_corpus = sys.argv[1]
auteur = sys.argv[2]          # par exemple : CononBethune
chemin_sortie = sys.argv[3]

# Signes qui se collent au mot précédent (pas d'espace avant)
PONCTUATION_COLLEE = {",", ";", ":", ".", "?", "!"}
# Apostrophes après lesquelles on ne met pas d'espace
APOSTROPHES = ("'", "’")
# Numéro de strophe qui suit une marque § : II, IV, 3...
NUMERO_STROPHE = re.compile(r"^[IVXLC\d]+\.?$")


def recoller(mots):
    """Recolle une liste de mots en un vers, avec les bonnes espaces."""
    texte = ""
    for mot in mots:
        if texte == "":
            texte = mot
        elif mot in PONCTUATION_COLLEE or texte.endswith(APOSTROPHES):
            texte += mot          # pas d'espace
        else:
            texte += " " + mot    # une espace normale
    return texte


def retirer_marques(mots):
    """Retire les marques de strophe : '§' et le numéro qui le suit."""
    resultat = []
    i = 0
    while i < len(mots):
        if mots[i] == "§":
            i += 1
            if i < len(mots) and NUMERO_STROPHE.match(mots[i]):
                i += 1            # on saute aussi le numéro
            continue
        resultat.append(mots[i])
        i += 1
    return resultat


vers = []          # liste de (référence, texte du vers)
reference = None
mots = []

with open(chemin_corpus, encoding="utf-8") as fichier:
    fichier.readline()  # on saute l'en-tête

    for ligne in fichier:
        colonnes = ligne.rstrip("\n").split("\t")
        token = colonnes[0]
        if token == "":
            continue

        if token.startswith("[REF:"):
            if reference is not None and mots:
                vers.append((reference, recoller(retirer_marques(mots))))
            reference = token[len("[REF:"):-1]
            mots = []
        else:
            mots.append(token)

if reference is not None and mots:
    vers.append((reference, recoller(retirer_marques(mots))))

vers_auteur = [(ref, texte) for ref, texte in vers if ref.startswith(auteur) and texte]

with open(chemin_sortie, "w", encoding="utf-8") as sortie:
    for ref, texte in vers_auteur:
        sortie.write(f"{ref}\t{texte}\n")

print(f"{len(vers_auteur)} vers de {auteur} écrits dans {chemin_sortie}")
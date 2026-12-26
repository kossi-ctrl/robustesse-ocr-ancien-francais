# aligner_vers.py
# Associe chaque vers du corpus à la ligne la plus ressemblante de l'OCR,
# puis retire les numéros de strophe et de vers restants en s'aidant du corpus.
# Usage : python scripts/aligner_vers.py vers_corpus.txt texte_ocr.txt sortie.tsv ligne_debut

import re
import sys
from difflib import SequenceMatcher

chemin_corpus = sys.argv[1]
chemin_ocr = sys.argv[2]
chemin_sortie = sys.argv[3]
ligne_debut = int(sys.argv[4])   # numéro de la ligne OCR où commencent les chansons

FENETRE = 40                # lignes OCR examinées après la dernière trouvée
SCORE_MINIMUM = 0.7         # seuil dans la fenêtre
SCORE_MINIMUM_LOIN = 0.85   # seuil plus strict quand on cherche dans toute la suite

MOTIF_DEBUT = re.compile(r"^([IVXLivxlnmu1]{1,4}[.\-]?)\s+")
MOTIF_FIN = re.compile(r"\s+([0-9IilgoOS]{1,3})$")


def nettoyer_ligne_ocr(ligne):
    """Nettoyage simple, utilisé pour la recherche des paires."""
    ligne = re.sub(r"^[IVXLivxl1]+\.\s+", "", ligne)
    ligne = re.sub(r"\s+[\dil]*\d[\dil]*$", "", ligne)
    return ligne.strip()


def nettoyer_selon_corpus(ocr, vers):
    """Retire un numéro au début ou à la fin, seulement s'il n'est pas dans le vers du corpus."""
    mots_vers = vers.split()

    debut = MOTIF_DEBUT.match(ocr)
    if debut and mots_vers and debut.group(1) != mots_vers[0]:
        ocr = ocr[debut.end():]

    fin = MOTIF_FIN.search(ocr)
    if fin and mots_vers and fin.group(1) != mots_vers[-1]:
        ocr = ocr[:fin.start()]

    return ocr.strip()


def ressemblance(a, b):
    """Score entre 0 (rien en commun) et 1 (identique)."""
    return SequenceMatcher(None, a, b).ratio()


def meilleure_ligne(vers, debut, fin):
    """Cherche, entre debut et fin, la ligne OCR la plus ressemblante au vers."""
    meilleur_score, meilleure_position = 0, None
    for i in range(debut, fin):
        score = ressemblance(vers, lignes_ocr[i])
        if score > meilleur_score:
            meilleur_score, meilleure_position = score, i
    return meilleur_score, meilleure_position


# Lecture du corpus : (référence, vers)
vers_corpus = []
with open(chemin_corpus, encoding="utf-8") as fichier:
    for ligne in fichier:
        reference, texte = ligne.rstrip("\n").split("\t")
        vers_corpus.append((reference, texte))

# Lecture de l'OCR à partir de la ligne de début, nettoyage simple, lignes vides retirées
with open(chemin_ocr, encoding="utf-8") as fichier:
    lignes = fichier.read().split("\n")[ligne_debut - 1:]
lignes_ocr = [nettoyer_ligne_ocr(l) for l in lignes]
lignes_ocr = [l for l in lignes_ocr if l != ""]

# Alignement
paires = []
non_trouves = []
position = 0
nb_recherches_loin = 0

for reference, vers in vers_corpus:
        # 1. Recherche dans la fenêtre (petite fenêtre pour les vers courts, souvent répétés)
    taille_fenetre = 5 if len(vers) < 15 else FENETRE
    score, trouve = meilleure_ligne(vers, position, min(position + taille_fenetre, len(lignes_ocr)))

        # 2. Sinon, recherche dans toute la suite, avec un seuil plus strict,
    #    seulement pour les vers assez longs (les vers courts sont trop ambigus)
    if score < SCORE_MINIMUM:
        trouve = None
        if len(vers) >= 15:
            score, trouve = meilleure_ligne(vers, position, len(lignes_ocr))
            nb_recherches_loin += 1
            if score < SCORE_MINIMUM_LOIN:
                trouve = None

    if trouve is not None:
        ocr = nettoyer_selon_corpus(lignes_ocr[trouve], vers)
        paires.append((reference, vers, ocr, ressemblance(vers, ocr)))
        position = trouve + 1
    else:
        non_trouves.append(reference)

# Écriture des paires
with open(chemin_sortie, "w", encoding="utf-8") as sortie:
    sortie.write("reference\tcorpus\tocr\tscore\n")
    for reference, vers, ocr, score in paires:
        sortie.write(f"{reference}\t{vers}\t{ocr}\t{score:.3f}\n")

identiques = sum(1 for _, vers, ocr, _ in paires if vers == ocr)
print(f"Vers alignés : {len(paires)} sur {len(vers_corpus)}")
print(f"Paires identiques (aucune erreur) : {identiques}")
print(f"Recherches dans toute la suite : {nb_recherches_loin}")
print(f"Vers non trouvés : {len(non_trouves)} {non_trouves[:5]}")
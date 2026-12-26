# bruit_ocr_reel.py
# Méthode C : abîme le fichier de test selon les erreurs mesurées sur de vrais OCR
# (Gallica pour Conon de Béthune, Tesseract pour Thibaut de Champagne).

import csv
import random
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# ---------- Réglages ----------
GRAINE = 42
NIVEAUX = {
    "cer01": 0.01,
    "cer025": 0.025,
    "cer05": 0.05,
    "cer10": 0.10,
}
CHEMIN_ENTREE = Path("fro-v1-data/test.tsv")
DOSSIER_SORTIE = Path("fro-v1-data/bruit")
CHEMIN_TABLE = Path("ocr/confusions-total.csv")
FICHIERS_PAIRES = [Path("ocr/conon-paires.tsv"), Path("ocr/thibaut-paires.tsv")]
PLAFOND = 0.9   # une lettre ne peut pas avoir plus de 90 % de chances d'être abîmée


def lettres(texte):
    """Lettres d'un texte, après normalisation de l'encodage (NFC)."""
    texte = unicodedata.normalize("NFC", texte)
    return [c for c in texte if c.isalpha()]


# ---------- 1. Construire le modèle d'erreurs à partir des mesures ----------

# Fréquence de chaque lettre dans les vers alignés (le texte correct)
frequence_mesure = Counter()
for chemin in FICHIERS_PAIRES:
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in csv.DictReader(fichier, delimiter="\t"):
            frequence_mesure.update(lettres(ligne["corpus"]))
total_lettres_mesure = sum(frequence_mesure.values())

# Erreurs mesurées, rangées par lettre d'origine
erreurs_par_lettre = defaultdict(Counter)   # lettre -> {(type, cible): nombre}
ajouts = Counter()                          # lettre ajoutée -> nombre
with open(CHEMIN_TABLE, encoding="utf-8") as fichier:
    for ligne in csv.DictReader(fichier):
        nombre = int(ligne["nombre"])
        if ligne["type"] == "ajout":
            ajouts[ligne["cible"]] += nombre
        else:
            erreurs_par_lettre[ligne["source"]][(ligne["type"], ligne["cible"])] += nombre

# Taux d'erreur mesuré de chaque lettre, et taux d'ajout
taux_lettre = {
    lettre: sum(erreurs.values()) / frequence_mesure[lettre]
    for lettre, erreurs in erreurs_par_lettre.items()
    if frequence_mesure[lettre] > 0
}
taux_ajout = sum(ajouts.values()) / total_lettres_mesure


# ---------- 2. Trouver le facteur qui donne le CER visé ----------

def lire_tokens_test():
    tokens = []
    with open(CHEMIN_ENTREE, encoding="utf-8") as fichier:
        fichier.readline()
        for ligne in fichier:
            ligne = ligne.rstrip("\n")
            if ligne.strip():
                tokens.append(ligne.split("\t")[0])
    return tokens


frequence_test = Counter()
for token in lire_tokens_test():
    frequence_test.update(lettres(token))
total_lettres_test = sum(frequence_test.values())


def cer_attendu(facteur):
    """CER qu'on obtiendrait en moyenne sur le fichier de test avec ce facteur."""
    erreurs = sum(
        nombre * min(facteur * taux_lettre.get(lettre, 0), PLAFOND)
        for lettre, nombre in frequence_test.items()
    )
    return erreurs / total_lettres_test + facteur * taux_ajout


def trouver_facteur(cer_vise):
    """Recherche par dichotomie du facteur qui donne le CER visé."""
    bas, haut = 0.0, 10000.0
    for _ in range(60):
        milieu = (bas + haut) / 2
        if cer_attendu(milieu) < cer_vise:
            bas = milieu
        else:
            haut = milieu
    return (bas + haut) / 2


# ---------- 3. Abîmer les mots ----------

def tirer(compteur, hasard):
    """Tire un élément d'un Counter, proportionnellement à son nombre."""
    elements = list(compteur.keys())
    poids = list(compteur.values())
    return hasard.choices(elements, weights=poids)[0]


def abimer_mot(mot, facteur, hasard):
    resultat = []
    for caractere in mot:
        if not caractere.isalpha():
            resultat.append(caractere)
            continue

        lettre = unicodedata.normalize("NFC", caractere)
        probabilite = min(facteur * taux_lettre.get(lettre, 0), PLAFOND)

        if hasard.random() < probabilite:
            type_erreur, cible = tirer(erreurs_par_lettre[lettre], hasard)
            if type_erreur == "remplacement":
                resultat.append(cible)
            # suppression : on n'ajoute rien
        else:
            resultat.append(caractere)

        if hasard.random() < facteur * taux_ajout:
            resultat.append(tirer(ajouts, hasard))

    mot_abime = "".join(resultat)
    return mot_abime if mot_abime else mot


def abimer_fichier(facteur, chemin_sortie):
    hasard = random.Random(GRAINE)
    nb_mots = nb_modifies = 0
    with open(CHEMIN_ENTREE, encoding="utf-8") as entree, \
         open(chemin_sortie, "w", encoding="utf-8") as sortie:
        sortie.write(entree.readline())
        for ligne in entree:
            ligne = ligne.rstrip("\n")
            if ligne.strip() == "":
                sortie.write("\n")
                continue
            colonnes = ligne.split("\t")
            token_abime = abimer_mot(colonnes[0], facteur, hasard)
            nb_mots += 1
            if token_abime != colonnes[0]:
                nb_modifies += 1
            colonnes[0] = token_abime
            sortie.write("\t".join(colonnes) + "\n")
    return nb_mots, nb_modifies


# ---------- Programme principal ----------
print(f"Modèle : {len(taux_lettre)} lettres sujettes à erreur, "
      f"taux d'ajout {100 * taux_ajout:.3f} %\n")

DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)
for nom, cer in NIVEAUX.items():
    facteur = trouver_facteur(cer)
    chemin_sortie = DOSSIER_SORTIE / f"test-reel-{nom}.tsv"
    nb_mots, nb_modifies = abimer_fichier(facteur, chemin_sortie)
    print(f"{nom} : facteur {facteur:.1f}, CER attendu {100 * cer_attendu(facteur):.2f} %, "
          f"{nb_modifies} mots modifiés ({100 * nb_modifies / nb_mots:.1f} %)")
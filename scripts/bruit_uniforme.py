# bruit_uniforme.py
# Méthode A : ajoute des erreurs d'OCR uniformes au fichier de test.
# Produit un fichier par niveau d'erreur (CER), comme Blouin et al. (2022).

import random
from pathlib import Path

# ---------- Réglages ----------
ALPHABET = "abcdefghijklmnopqrstuvwxyz"
GRAINE = 42
NIVEAUX = {
    "cer01": 0.01,
    "cer025": 0.025,
    "cer05": 0.05,
    "cer10": 0.10,
}
CHEMIN_ENTREE = Path("fro-v1-data/test.tsv")
DOSSIER_SORTIE = Path("fro-v1-data/bruit")


def abimer_mot(mot, cer, hasard):
    """Renvoie le mot avec des erreurs aléatoires sur ses lettres."""
    resultat = []

    for lettre in mot:
        # Les caractères qui ne sont pas des lettres restent intacts
        if not lettre.isalpha():
            resultat.append(lettre)
            continue

        # Pas d'erreur sur cette lettre (cas le plus fréquent)
        if hasard.random() >= cer:
            resultat.append(lettre)
            continue

        # Erreur : on tire au sort son type
        type_erreur = hasard.choice(["remplacement", "suppression", "ajout"])

        if type_erreur == "remplacement":
            nouvelle = hasard.choice(ALPHABET.replace(lettre.lower(), ""))
            resultat.append(nouvelle)
        elif type_erreur == "suppression":
            pass  # on n'ajoute rien : la lettre disparaît
        else:  # ajout
            resultat.append(lettre)
            resultat.append(hasard.choice(ALPHABET))

    mot_abime = "".join(resultat)

    # Un mot ne doit jamais disparaître complètement
    if mot_abime == "":
        mot_abime = mot

    return mot_abime


def abimer_fichier(cer, chemin_sortie):
    """Abîme la colonne token de tout le fichier de test."""
    hasard = random.Random(GRAINE)
    nb_mots = 0
    nb_mots_modifies = 0

    with open(CHEMIN_ENTREE, encoding="utf-8") as entree, \
         open(chemin_sortie, "w", encoding="utf-8") as sortie:

        # L'en-tête est recopié tel quel
        sortie.write(entree.readline())

        for ligne in entree:
            ligne = ligne.rstrip("\n")

            # Les lignes vides (séparations entre phrases) sont gardées
            if ligne.strip() == "":
                sortie.write("\n")
                continue

            colonnes = ligne.split("\t")
            token = colonnes[0]
            token_abime = abimer_mot(token, cer, hasard)

            nb_mots += 1
            if token_abime != token:
                nb_mots_modifies += 1

            # Seule la colonne token change ; lemma et POS restent intacts
            colonnes[0] = token_abime
            sortie.write("\t".join(colonnes) + "\n")

    return nb_mots, nb_mots_modifies


# ---------- Programme principal ----------
DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)

for nom, cer in NIVEAUX.items():
    chemin_sortie = DOSSIER_SORTIE / f"test-uniforme-{nom}.tsv"
    nb_mots, nb_modifies = abimer_fichier(cer, chemin_sortie)
    pourcentage = 100 * nb_modifies / nb_mots
    print(f"{nom} : {nb_modifies} mots modifiés sur {nb_mots} "
          f"({pourcentage:.1f} %) -> {chemin_sortie}")
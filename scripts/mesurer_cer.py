# mesurer_cer.py
# Mesure le CER réel des fichiers abîmés, par rapport au fichier de test d'origine.

from pathlib import Path

CHEMIN_REFERENCE = Path("fro-v1-data/test.tsv")
DOSSIER_BRUIT = Path("fro-v1-data/bruit")


def distance_edition(a, b):
    """Nombre minimum de remplacements, suppressions et ajouts pour passer de a à b."""
    precedente = list(range(len(b) + 1))

    for i, lettre_a in enumerate(a, start=1):
        courante = [i]
        for j, lettre_b in enumerate(b, start=1):
            cout = 0 if lettre_a == lettre_b else 1
            courante.append(min(
                precedente[j] + 1,           # suppression
                courante[j - 1] + 1,         # ajout
                precedente[j - 1] + cout,    # remplacement (ou rien si identiques)
            ))
        precedente = courante

    return precedente[-1]


def lire_tokens(chemin):
    """Renvoie la liste des mots (colonne token) d'un fichier, sans en-tête ni lignes vides."""
    tokens = []
    with open(chemin, encoding="utf-8") as fichier:
        fichier.readline()  # on saute l'en-tête
        for ligne in fichier:
            ligne = ligne.rstrip("\n")
            if ligne.strip() == "":
                continue
            tokens.append(ligne.split("\t")[0])
    return tokens


# ---------- Programme principal ----------
reference = lire_tokens(CHEMIN_REFERENCE)
nb_lettres = sum(1 for mot in reference for lettre in mot if lettre.isalpha())
print(f"Fichier de référence : {len(reference)} mots, {nb_lettres} lettres\n")

for chemin in sorted(DOSSIER_BRUIT.glob("*.tsv")):
    abimes = lire_tokens(chemin)

    # Vérification : les deux fichiers doivent avoir le même nombre de mots
    if len(abimes) != len(reference):
        print(f"{chemin.name} : ERREUR, {len(abimes)} mots au lieu de {len(reference)}")
        continue

    nb_erreurs = sum(distance_edition(r, a) for r, a in zip(reference, abimes))
    cer = 100 * nb_erreurs / nb_lettres
    print(f"{chemin.name} : {nb_erreurs} erreurs -> CER mesuré = {cer:.2f} %")
"""
bruit_par_type.py
Crée des versions bruitées du fichier de test, UN TYPE DE BRUIT À LA FOIS,
puis une version avec TOUS LES BRUITS mélangés.

Les 7 versions :
  - remplacement : une lettre devient une autre lettre au hasard   (eglise -> cglise)
  - suppression  : une lettre disparaît                            (rois -> ros)
  - ajout        : une lettre au hasard est ajoutée                 (il -> ilx)
  - accents      : un accent est ajouté ou enlevé sur une voyelle   (qui -> quï)
  - ressemblance : l'OCR confond des lettres de forme proche        (li -> ii, cort -> eort, m -> rn)
  - majuscules   : une majuscule devient minuscule, ou l'inverse    (rois -> rOis)
  - tous         : chaque erreur prend au hasard un des 6 types ci-dessus

Chaque version est produite à 4 niveaux de CER : 1 ; 2,5 ; 5 et 10 %.
Comme dans bruit_uniforme.py, seules les lettres sont touchées : la ponctuation
et les espaces restent intacts, et les colonnes lemma et POS ne changent pas
(ce sont les bonnes réponses, la « référence »).

Pour que les versions soient comparables, le CER est toujours calculé sur
TOUTES les lettres du test : quand un type ne touche qu'une partie des
lettres (les voyelles pour les accents, certaines lettres pour les ressemblances),
la probabilité d'erreur sur ces lettres est augmentée en conséquence.

Utilisation (depuis le dossier du projet) :
    python scripts/bruit_par_type.py
Résultat : fro-v1-data/bruit-types/test-<type>-cer<niveau>.tsv  (28 fichiers)
"""

import random
from pathlib import Path

TEST = Path("fro-v1-data/test.tsv")
SORTIE = Path("fro-v1-data/bruit-types")
GRAINE = 42
NIVEAUX = {"cer01": 0.01, "cer025": 0.025, "cer05": 0.05, "cer10": 0.10}
TYPES = ["remplacement", "suppression", "ajout", "accents", "ressemblance", "majuscules", "tous"]

ALPHABET = "abcdefghijklmnopqrstuvwxyz"

# Voyelles et leurs formes accentuées possibles
ACCENTS = {
    "a": "àáâä", "e": "éèêë", "i": "ïî", "o": "ôö", "u": "üûù", "y": "ÿ",
}
SANS_ACCENT = {acc: base for base, liste in ACCENTS.items() for acc in liste}

# Lettres que l'OCR confond souvent, parce qu'elles se ressemblent
RESSEMBLANCES = {
    "l": ["i", "I", "t"], "i": ["l", "j"], "I": ["l", "1"], "t": ["l", "f"],
    "c": ["e"], "e": ["c", "o"], "o": ["e", "a"], "a": ["o"],
    "u": ["n", "v"], "n": ["u", "r"], "v": ["u", "y"], "h": ["b", "li"],
    "b": ["h"], "f": ["t", "s"], "s": ["f"], "m": ["rn", "in"], "r": ["t"],
}


def peut_avoir_accent(c):
    return c.lower() in ACCENTS or c.lower() in SANS_ACCENT


def changer_accent(c, hasard):
    """Ajoute un accent à une voyelle simple, ou l'enlève à une voyelle accentuée."""
    majuscule = c.isupper()
    m = c.lower()
    if m in SANS_ACCENT:
        nouveau = SANS_ACCENT[m]                   # quï -> qui
    else:
        nouveau = hasard.choice(ACCENTS[m])        # qui -> quï
    return nouveau.upper() if majuscule else nouveau


def peut_ressembler(c):
    return c in RESSEMBLANCES


def lettre_au_hasard(c, hasard):
    l = hasard.choice(ALPHABET)
    return l.upper() if c.isupper() else l


def abimer_mot(mot, type_bruit, p_lettre, p_voyelle, p_ressemblance, hasard):
    """Abîme un mot selon le type de bruit choisi."""
    resultat = []
    for i, c in enumerate(mot):
        if not c.isalpha():
            resultat.append(c)
            continue

        # Probabilité d'erreur sur cette lettre
        if type_bruit == "accents":
            p = p_voyelle if peut_avoir_accent(c) else 0.0
        elif type_bruit == "ressemblance":
            p = p_ressemblance if peut_ressembler(c) else 0.0
        else:
            p = p_lettre
        if hasard.random() >= p:
            resultat.append(c)
            continue

        # Type d'erreur à appliquer
        t = type_bruit
        if t == "tous":
            possibles = ["remplacement", "suppression", "ajout", "majuscules"]
            if peut_avoir_accent(c):
                possibles.append("accents")
            if peut_ressembler(c):
                possibles.append("ressemblance")
            t = hasard.choice(possibles)

        if t == "remplacement":
            nouvelle = lettre_au_hasard(c, hasard)
            while nouvelle.lower() == c.lower():
                nouvelle = lettre_au_hasard(c, hasard)
            resultat.append(nouvelle)
        elif t == "suppression":
            # On ne supprime pas la seule lettre d'un mot : le mot disparaîtrait
            nb_lettres = sum(1 for x in mot if x.isalpha())
            if nb_lettres > 1:
                continue
            resultat.append(c)
        elif t == "ajout":
            resultat.append(c)
            resultat.append(lettre_au_hasard(c, hasard))
        elif t == "accents":
            resultat.append(changer_accent(c, hasard))
        elif t == "ressemblance":
            resultat.append(hasard.choice(RESSEMBLANCES[c]))
        elif t == "majuscules":
            resultat.append(c.lower() if c.isupper() else c.upper())
    return "".join(resultat)


# ---------------------------------------------------------------
# Lecture du test
# ---------------------------------------------------------------
lignes = TEST.read_text(encoding="utf-8").split("\n")
entete = lignes[0].split("\t")
col_forme = entete.index("token")

formes = [l.split("\t")[col_forme] for l in lignes[1:] if l]
nb_lettres = sum(1 for f in formes for c in f if c.isalpha())
nb_voyelles = sum(1 for f in formes for c in f if c.isalpha() and peut_avoir_accent(c))
nb_ressemblantes = sum(1 for f in formes for c in f if peut_ressembler(c))
print(f"{nb_lettres} lettres dans le test, dont {nb_voyelles} voyelles "
      f"et {nb_ressemblantes} lettres « confondables »")

SORTIE.mkdir(parents=True, exist_ok=True)
for type_bruit in TYPES:
    for nom_niveau, cer in NIVEAUX.items():
        hasard = random.Random(f"{GRAINE}-{type_bruit}-{nom_niveau}")
        p_lettre = cer
        p_voyelle = min(1.0, cer * nb_lettres / nb_voyelles)
        p_ressemblance = min(1.0, cer * nb_lettres / nb_ressemblantes)

        nouvelles = [lignes[0]]
        mots_touches = total = 0
        for ligne in lignes[1:]:
            if not ligne:
                nouvelles.append(ligne)
                continue
            cases = ligne.split("\t")
            avant = cases[col_forme]
            cases[col_forme] = abimer_mot(avant, type_bruit, p_lettre, p_voyelle,
                                           p_ressemblance, hasard)
            total += 1
            mots_touches += cases[col_forme] != avant
            nouvelles.append("\t".join(cases))

        chemin = SORTIE / f"test-{type_bruit}-{nom_niveau}.tsv"
        chemin.write_text("\n".join(nouvelles), encoding="utf-8")
        print(f"{chemin.name:32s} {100 * mots_touches / total:5.1f} % des mots modifiés")

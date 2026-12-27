"""
crf_pos.py
Méthode traditionnelle pour l'étiquetage morphosyntaxique (POS) : un CRF.

Principe :
  Un CRF (champ aléatoire conditionnel) étiquette une phrase entière.
  Il ne lit pas les mots lettre par lettre comme Pie : il utilise des
  CARACTÉRISTIQUES choisies à la main pour chaque mot :
    - la forme en minuscules ;
    - ses 1, 2 et 3 premières et dernières lettres (préfixes, suffixes) ;
    - s'il commence par une majuscule, s'il contient un chiffre ;
    - la forme du mot précédent et du mot suivant.
  Pendant l'entraînement, il apprend quel poids donner à chaque
  caractéristique, et quelles étiquettes se suivent souvent.

On évalue sur le test propre et sur tous les fichiers abîmés,
avec les mêmes catégories que Pie (tous / connus / inconnus).

Installation (une seule fois) :
    uv pip install sklearn-crfsuite
Utilisation (depuis ~/Desktop/projet-tal) :
    python scripts/crf_pos.py
Résultats : resultats/crf.csv  (et le modèle dans models/crf-pos.crfsuite)
Si le modèle existe déjà, il est rechargé au lieu d'être réentraîné.
"""

import csv
import glob
import time
from pathlib import Path

import sklearn_crfsuite

ENTRAINEMENT = "fro-v1-data/train.tsv"
TESTS = (["fro-v1-data/test.tsv"]
         + sorted(glob.glob("fro-v1-data/bruit/test-*.tsv"))          # méthodes A et C
         + sorted(glob.glob("fro-v1-data/bruit-types/test-*.tsv")))   # un type de bruit à la fois
SORTIE = Path("resultats/crf.csv")
MODELE = Path("models/crf-pos.crfsuite")
NB_ITERATIONS = 100        # nombre de passages d'optimisation


def lire_phrases(chemin):
    """Renvoie une liste de phrases ; chaque phrase est une liste de (forme, POS).
    Les phrases sont séparées par une ligne vide."""
    phrases, phrase = [], []
    with open(chemin, encoding="utf-8") as f:
        entete = f.readline().rstrip("\n").split("\t")
        col_forme, col_pos = entete.index("token"), entete.index("POS")
        for ligne in f:
            ligne = ligne.rstrip("\n")
            if not ligne:
                if phrase:
                    phrases.append(phrase)
                    phrase = []
                continue
            cases = ligne.split("\t")
            phrase.append((cases[col_forme], cases[col_pos]))
    if phrase:
        phrases.append(phrase)
    return phrases


def caracteristiques_mot(phrase, i):
    """Les caractéristiques du mot n° i, sous forme de petites chaînes
    (ex. 'suf2=ue'). Le CRF apprend un poids pour chacune."""
    mot = phrase[i][0]
    m = mot.lower()
    carac = [
        "biais",                       # caractéristique toujours présente
        "mot=" + m,
        "pre1=" + m[:1], "pre2=" + m[:2], "pre3=" + m[:3],
        "suf1=" + m[-1:], "suf2=" + m[-2:], "suf3=" + m[-3:],
        "longueur=" + str(min(len(m), 8)),
    ]
    if mot[:1].isupper():
        carac.append("majuscule")
    if any(c.isdigit() for c in mot):
        carac.append("chiffre")
    if not any(c.isalpha() for c in mot):
        carac.append("ponctuation")

    # Mots voisins
    if i > 0:
        carac.append("mot-1=" + phrase[i - 1][0].lower())
    else:
        carac.append("DEBUT")
    if i < len(phrase) - 1:
        carac.append("mot+1=" + phrase[i + 1][0].lower())
    else:
        carac.append("FIN")
    return carac


def preparer(phrases):
    X = [[caracteristiques_mot(p, i) for i in range(len(p))] for p in phrases]
    y = [[pos for _, pos in p] for p in phrases]
    return X, y


def pourcentage(bons, total):
    return round(100 * bons / total, 2) if total else 0.0


# ---------------------------------------------------------------
# 1. Entraînement
# ---------------------------------------------------------------
print("Lecture de l'entraînement...")
phrases_train = lire_phrases(ENTRAINEMENT)
vocabulaire = {forme for p in phrases_train for forme, _ in p}   # pour connus / inconnus
X_train, y_train = preparer(phrases_train)
print(f"  {len(phrases_train)} phrases, {sum(len(p) for p in phrases_train)} tokens")

if MODELE.exists():
    # Le modèle a déjà été entraîné : on le recharge au lieu de recommencer (11 minutes)
    print(f"Modèle déjà entraîné trouvé ({MODELE}) : on le recharge.")
    del X_train, y_train
    crf = sklearn_crfsuite.CRF(model_filename=str(MODELE))
else:
    print(f"Entraînement du CRF ({NB_ITERATIONS} itérations, cela peut prendre 10 à 30 minutes)...")
    debut = time.time()
    MODELE.parent.mkdir(exist_ok=True)
    crf = sklearn_crfsuite.CRF(
        algorithm="lbfgs",
        c1=0.1,                    # régularisation L1 : élimine les caractéristiques inutiles
        c2=0.1,                    # régularisation L2 : évite les poids trop forts
        max_iterations=NB_ITERATIONS,
        all_possible_transitions=True,
        model_filename=str(MODELE),
        verbose=False,
    )
    crf.fit(X_train, y_train)
    del X_train, y_train            # libère la mémoire
    print(f"  terminé en {round((time.time() - debut) / 60, 1)} minutes")

# ---------------------------------------------------------------
# 2. Évaluation sur chaque fichier de test
# ---------------------------------------------------------------
SORTIE.parent.mkdir(exist_ok=True)
with open(SORTIE, "w", newline="", encoding="utf-8") as f_out:
    ecrivain = csv.writer(f_out)
    ecrivain.writerow(["fichier", "tous", "connus", "inconnus", "nb_inconnus"])

    for chemin in TESTS:
        phrases = lire_phrases(chemin)
        X, y = preparer(phrases)
        predictions = crf.predict(X)

        bons = total = bons_c = total_c = bons_i = total_i = 0
        for phrase, vrais, predits in zip(phrases, y, predictions):
            for (forme, _), vrai, predit in zip(phrase, vrais, predits):
                juste = vrai == predit
                total += 1
                bons += juste
                if forme in vocabulaire:
                    total_c += 1
                    bons_c += juste
                else:
                    total_i += 1
                    bons_i += juste

        nom = Path(chemin).stem
        ligne = [nom, pourcentage(bons, total), pourcentage(bons_c, total_c),
                 pourcentage(bons_i, total_i), total_i]
        ecrivain.writerow(ligne)
        print(f"{nom:28s} tous {ligne[1]:6.2f}  connus {ligne[2]:6.2f}  "
              f"inconnus {ligne[3]:6.2f}  ({total_i} inconnus)")

print(f"\nRésultats enregistrés dans {SORTIE}")

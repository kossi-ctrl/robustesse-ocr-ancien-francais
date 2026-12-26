# analyser_erreurs.py
# Analyse les prédictions exportées par pie eval sur un fichier de test abîmé.
# Usage : python scripts/analyser_erreurs.py export.json test_original.tsv

import json
import sys
from collections import Counter, defaultdict

chemin_export = sys.argv[1]
chemin_original = sys.argv[2]

# Prédictions du modèle
with open(chemin_export, encoding="utf-8") as fichier:
    donnees = json.load(fichier)
tache = list(donnees["tasks"].keys())[0]           # "POS" ou "lemma"
export = donnees["tasks"][tache]
tokens_abimes = export["tokens"]
bonnes_reponses = export["trues"]
predictions = export["preds"]

# Mots d'origine, dans le même ordre
tokens_originaux = []
with open(chemin_original, encoding="utf-8") as fichier:
    fichier.readline()
    for ligne in fichier:
        ligne = ligne.rstrip("\n")
        if ligne.strip():
            tokens_originaux.append(ligne.split("\t")[0])

assert len(tokens_originaux) == len(tokens_abimes), "Les fichiers n'ont pas le même nombre de mots"


def exactitude(indices):
    """Pourcentage de bonnes prédictions parmi les positions données."""
    if not indices:
        return 0.0
    bons = sum(1 for i in indices if predictions[i] == bonnes_reponses[i])
    return 100 * bons / len(indices)


# 1. Mots abîmés et mots intacts
intacts = [i for i in range(len(tokens_abimes)) if tokens_abimes[i] == tokens_originaux[i]]
abimes = [i for i in range(len(tokens_abimes)) if tokens_abimes[i] != tokens_originaux[i]]
print(f"Tâche : {tache}")
print(f"Mots intacts : {len(intacts)} -> exactitude {exactitude(intacts):.2f} %")
print(f"Mots abîmés  : {len(abimes)} -> exactitude {exactitude(abimes):.2f} %\n")

# 2. Les "a" restés "a", et les "a" devenus "à"
a_intacts = [i for i in intacts if tokens_originaux[i] in ("a", "A")]
a_accentues = [i for i in abimes
               if tokens_originaux[i] in ("a", "A") and tokens_abimes[i] in ("à", "À")]
print(f"'a' restés 'a'   : {len(a_intacts)} -> exactitude {exactitude(a_intacts):.2f} %")
print(f"'a' devenus 'à'  : {len(a_accentues)} -> exactitude {exactitude(a_accentues):.2f} %\n")

# 3. Les erreurs les plus fréquentes sur les mots abîmés
print("Erreurs les plus fréquentes sur les mots abîmés : bonne réponse -> prédiction")
confusions = Counter((bonnes_reponses[i], predictions[i])
                     for i in abimes if predictions[i] != bonnes_reponses[i])
for (vrai, predit), nombre in confusions.most_common(10):
    print(f"  {vrai:10} -> {predit:10} : {nombre}")

# 4. Les mots d'origine les plus souvent abîmés, avec l'exactitude sur chacun
print("\nMots les plus souvent abîmés : mot d'origine (nombre) -> exactitude | exemples")
positions_par_mot = defaultdict(list)
for i in abimes:
    positions_par_mot[tokens_originaux[i].lower()].append(i)

mots_tries = sorted(positions_par_mot.items(), key=lambda paire: len(paire[1]), reverse=True)
for mot, positions in mots_tries[:15]:
    exemples = Counter(tokens_abimes[i] for i in positions).most_common(3)
    exemples_texte = ", ".join(forme for forme, _ in exemples)
    print(f"  {mot:8} ({len(positions):4}) -> {exactitude(positions):6.2f} % | {exemples_texte}")
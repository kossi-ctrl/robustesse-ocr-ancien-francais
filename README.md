# Robustesse de la lemmatisation et de l'étiquetage de l'ancien français face aux erreurs d'OCR

Projet des cours de traitement automatique des langues (TAL) et d'apprentissage automatique
Master Humanités numériques – Ingénierie des données, CESR, Université de Tours
Auteurs : Kossi Zangbe, Kokou Dokanou
Enseignants : Carlos-Emiliano González-Gallardo (TAL), Farida Zehraoui (apprentissage automatique)
Janvier 2027

## Le projet en bref

Les lemmatiseurs neuronaux de l'ancien français atteignent environ 97,5 % d'exactitude, mais ils sont évalués sur des textes corrigés à la main. Ce projet mesure ce que deviennent ces scores quand le texte contient des **erreurs d'OCR**.

- **Modèle étudié** : Pie (PaPie 0.6.1), réentraîné avec la configuration de Camps et al. (2021) sur le corpus [OF3C](https://github.com/chartes/of3c), avec une nouvelle répartition 80 / 10 / 10.
- **Erreurs simulées** à 4 taux d'erreur par caractère (CER de 1 ; 2,5 ; 5 et 10 %), de deux façons :
  - **méthode A** : bruit uniforme (chaque lettre abîmée au hasard) ;
  - **méthode C** : erreurs dont la répartition est mesurée sur deux vrais OCR (Gallica et Tesseract) d'éditions d'ancien français.
- **Méthodes de comparaison** : un dictionnaire (lemme) et un CRF (POS).

## Principaux résultats

| | Texte propre | CER 10 %, bruit uniforme (A) | CER 10 %, erreurs mesurées (C) |
|---|---|---|---|
| Lemme – Pie | 97,54 | 79,82 | 85,52 |
| Lemme – dictionnaire | 90,00 | 66,02 | 65,95 |
| POS – Pie | 97,43 | 85,12 | 86,23 |
| POS – CRF | 96,50 | 84,83 | 85,49 |

Exactitude en % sur le corpus de test (121 214 tokens). La nature des erreurs compte pour la lemmatisation, beaucoup moins pour l'étiquetage.

## La partie apprentissage automatique

### Le problème

Les deux tâches relèvent de l'**apprentissage supervisé** : chaque mot du corpus est annoté à la main (lemme et étiquette POS), et le modèle apprend à prédire ces annotations.

- **Étiquetage (POS)** : un problème de **classification** (choisir une étiquette Cattex parmi un ensemble fini).
- **Lemmatisation** : un problème de **génération de séquence** (produire le lemme lettre par lettre).

### Les données

| Ensemble | Part | Tokens | Rôle |
|---|---|---|---|
| Entraînement | 80 % | 943 815 | ajuster les paramètres du modèle |
| Développement | 10 % | 118 931 | choisir le meilleur modèle (arrêt anticipé) |
| Test | 10 % | 121 214 | mesurer la performance finale, une seule fois |

La répartition se fait **par phrase** : aucune phrase n'apparaît dans deux ensembles, ce qui évite les **fuites de données**.

### Les trois modèles comparés

| Modèle | Tâche | Type | Réglages principaux |
|---|---|---|---|
| **Pie** (PaPie 0.6.1) | lemme et POS | réseau de neurones récurrent (encodeur bidirectionnel, décodeur à attention pour le lemme) | optimiseur Ranger, taux d'apprentissage 0,0049, *dropout* 0,32 (lemme), arrêt anticipé avec patience 5 |
| **CRF** (`sklearn-crfsuite`) | POS | apprentissage automatique traditionnel, caractéristiques choisies à la main (forme, préfixes, suffixes, majuscule, mots voisins) | L-BFGS, 100 itérations, régularisation L1 et L2 (c1 = c2 = 0,1) |
| **Dictionnaire** | lemme | référence sans apprentissage : lemme le plus fréquent de chaque forme | — |

### Entraînement

- Pie a été entraîné sur Kaggle (GPU NVIDIA T4) : **66 époques** pour le lemme (modèle retenu : époque 61, 5 h 57) et **57 époques** pour le POS (époque 52, 1 h 57). Les journaux sont dans `logs/`, la courbe d'apprentissage dans `figures/courbe-apprentissage.pdf`.
- Le CRF s'entraîne en environ 11 minutes sur un processeur ordinaire.

### Évaluation

- Mesure : **exactitude** (proportion de tokens correctement annotés), calculée sur tous les mots, les mots **connus** (vus à l'entraînement) et les mots **inconnus**.
- Les trois modèles sont évalués sur les mêmes fichiers : le test propre et les 8 versions abîmées (2 méthodes × 4 niveaux de CER).

## Contenu du dépôt

```
scripts/        programmes Python et shell (voir ci-dessous)
fro-v1-data/    fichier de répartition (fro-v1.memory.csv) et configurations de Pie (.json)
ocr/            tables des erreurs mesurées sur les OCR (confusions-*.csv)
resultats/      scores obtenus (sorties de pie eval, dictionnaire, CRF, synthèses)
figures/        graphiques de l'article (.pdf et .png)
logs/           journaux d'entraînement de Pie sur Kaggle
```

Ne sont **pas** inclus : le corpus OF3C (à cloner depuis son dépôt), les fichiers de données découpés, les modèles entraînés (trop lourds) et les images d'OCR.

### Les scripts, dans l'ordre d'utilisation

| Étape | Script | Rôle |
|---|---|---|
| Méthode A | `bruit_uniforme.py` | Ajoute un bruit uniforme au fichier de test |
| Méthode C | `extraire_texte_ocr.py` | Extrait le texte brut d'un OCR de Gallica |
| | `reconstruire_vers.py` | Reconstitue les vers à partir des tokens du corpus |
| | `aligner_vers.py` | Aligne les vers du corpus avec les lignes de l'OCR |
| | `compter_erreurs.py` | Compte les erreurs par distance d'édition |
| | `bruit_ocr_reel.py` | Applique le profil d'erreurs mesuré au fichier de test |
| Contrôle | `mesurer_cer.py` | Vérifie le CER réellement obtenu |
| Évaluation | `evaluer_bruit.sh` | Évalue les modèles Pie sur les fichiers abîmés |
| | `synthese_resultats.py` | Rassemble les scores dans un tableau |
| | `analyser_erreurs.py` | Analyse des erreurs mot par mot |
| Comparaison | `dictionnaire_lemmes.py` | Lemmatiseur par dictionnaire |
| | `crf_pos.py` | Étiqueteur CRF |
| Figures | `tracer_figures.py` | Graphiques des résultats |
| | `courbe_apprentissage.py` | Courbe d'apprentissage à partir des journaux |

## Reproduire l'expérience

### 1. Installation

```bash
git clone https://github.com/kossi-ctrl/robustesse-ocr-ancien-francais.git
cd robustesse-ocr-ancien-francais
git clone https://github.com/chartes/of3c.git

uv venv --python 3.10 .venv
source .venv/bin/activate
uv pip install pie-extended==0.1.6 sklearn-crfsuite matplotlib
```

### 2. Répartition des données

La répartition se fait avec **Protogenie 0.0.7**, dans un environnement à part (Protogenie impose une ancienne version de `click`, incompatible avec Pie) :

```bash
uv venv --python 3.10 .venv-proto
uv pip install --python .venv-proto/bin/python protogenie==0.0.7
```

Commandes utilisées, lancées depuis le dossier `of3c/tooling` avec la configuration de nettoyage de l'équipe (`config-lemma-pos.xml`) :

```bash
cd of3c/tooling
../../.venv-proto/bin/protogenie build config-lemma-pos.xml --output output-fro-v1 -t .8 -d .1 -e .1 --verbose
../../.venv-proto/bin/protogenie concat config-lemma-pos.xml output-fro-v1
cp lemma-pos.memory.csv output-fro-v1/fro-v1.memory.csv
cd ../..
```

`-t .8 -d .1 -e .1` : 80 % des phrases pour l'entraînement, 10 % pour le développement, 10 % pour le test. Protogenie enregistre le tirage dans un fichier « mémoire » (`fro-v1.memory.csv`).

Copier ensuite les fichiers là où les scripts les attendent :

```bash
mkdir -p fro-v1-data
cp of3c/tooling/output-fro-v1/train.tsv of3c/tooling/output-fro-v1/dev.tsv of3c/tooling/output-fro-v1/test.tsv fro-v1-data/
```

Résultat attendu : `train.tsv` (979 913 lignes, 943 815 tokens), `dev.tsv` (123 478 lignes, 118 931 tokens), `test.tsv` (125 766 lignes, 121 214 tokens).

**Pour retrouver exactement notre répartition**, il faut utiliser notre fichier `fro-v1-data/fro-v1.memory.csv` avec la commande `rebuild` de Protogenie, au lieu de `build` qui fait un nouveau tirage au hasard (voir `protogenie rebuild --help`).

### 3. Entraînement de Pie

Les modèles ont été entraînés sur Kaggle (GPU NVIDIA T4) : environ 6 h pour le lemme et 2 h pour le POS.

```bash
pie train fro-v1-data/fro-v1-lemma.json
pie train fro-v1-data/fro-v1-pos.json
```

Les chemins des fichiers `.json` pointent vers `/kaggle/working/` : adaptez-les à votre machine.

### 4. Erreurs, évaluation et figures

```bash
python scripts/bruit_uniforme.py
python scripts/bruit_ocr_reel.py
python scripts/mesurer_cer.py
bash scripts/evaluer_bruit.sh
python scripts/synthese_resultats.py
python scripts/dictionnaire_lemmes.py
python scripts/crf_pos.py
python scripts/tracer_figures.py
python scripts/courbe_apprentissage.py
```

## Références principales

- Camps J.-B., Clérice T., Duval F., Ing L., Kanaoka N., Pinche A. (2021). *Corpus and Models for Lemmatisation and POS-tagging of Old French*. [halshs-03353125](https://shs.hal.science/halshs-03353125)
- Manjavacas E., Kádár Á., Kestemont M. (2019). *Improving Lemmatization of Non-Standard Languages with Joint Learning*. NAACL 2019.
- Blouin B., Favre B., Auguste J. (2022). *Simulation d'erreurs d'OCR dans les systèmes de TAL pour le traitement de données anachroniques*. Atelier TAL-HN, TALN 2022.

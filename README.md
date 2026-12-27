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
  - **six types de bruit**, d'abord séparément puis tous ensemble : remplacement, suppression, ajout, accents, lettres qui se ressemblent (`l`/`i`, `c`/`e`, `m`/`rn`…), majuscules ;
  - **erreurs mesurées** : leur répartition est relevée sur deux vrais OCR (Gallica et Tesseract) d'éditions d'ancien français.
- **Méthodes de comparaison** : un dictionnaire (lemme) et un CRF (POS).

## Principaux résultats

Exactitude (%) à 10 % de CER, sur le corpus de test (121 214 tokens). Sur le texte propre : lemme 97,54 (Pie) et 90,00 (dictionnaire) ; POS 97,43 (Pie) et 96,50 (CRF).

| Bruit à 10 % de CER | Lemme – Pie | Lemme – dictionnaire | POS – Pie | POS – CRF |
|---|---|---|---|---|
| Majuscules | 96,93 | 89,76 | 97,20 | 96,10 |
| Accents | 90,56 | 64,26 | 90,80 | 86,41 |
| Ajout | 84,33 | 65,00 | 85,26 | 85,83 |
| Suppression | 79,56 | 68,52 | 86,61 | 84,43 |
| Lettres qui se ressemblent | 77,06 | 65,73 | 84,38 | 84,18 |
| Remplacement | 75,84 | 64,92 | 84,00 | 84,13 |
| Tous les bruits | 83,06 | 69,75 | 87,85 | 87,06 |
| Erreurs mesurées (vrais OCR) | 85,52 | 65,95 | 86,23 | 85,49 |

En bref :
- le **type de bruit** compte beaucoup pour le lemme (de 0,6 à 21,7 points perdus), moins pour le POS ;
- les **erreurs réelles**, surtout des accents, gênent moins le lemmatiseur que les remplacements ou suppressions au hasard ;
- **Pie** dépasse largement le dictionnaire, surtout face aux accents, mais le **CRF** reste à environ un point de Pie pour le POS.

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
- Les trois modèles sont évalués sur les mêmes fichiers : le test propre, les 28 versions bruitées par type (7 versions × 4 niveaux de CER) et les 4 versions avec les erreurs mesurées.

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
| Types de bruit | `bruit_par_type.py` | Crée les versions bruitées, un type de bruit à la fois, puis tous ensemble |
| | `bruit_uniforme.py` | Premier essai : bruit uniforme (remplacement, suppression, ajout mélangés) |
| Erreurs mesurées | `extraire_texte_ocr.py` | Extrait le texte brut d'un OCR de Gallica |
| | `reconstruire_vers.py` | Reconstitue les vers à partir des tokens du corpus |
| | `aligner_vers.py` | Aligne les vers du corpus avec les lignes de l'OCR |
| | `compter_erreurs.py` | Compte les erreurs par distance d'édition |
| | `bruit_ocr_reel.py` | Applique le profil d'erreurs mesuré au fichier de test |
| Contrôle | `mesurer_cer.py` | Vérifie le CER réellement obtenu |
| Évaluation | `evaluer_types.sh` | Évalue Pie sur les versions bruitées par type |
| | `evaluer_bruit.sh` | Évalue Pie sur les versions avec les erreurs mesurées |
| | `synthese_resultats.py` | Rassemble les scores dans un tableau |
| | `analyser_erreurs.py` | Analyse des erreurs mot par mot |
| Comparaison | `dictionnaire_lemmes.py` | Lemmatiseur par dictionnaire |
| | `crf_pos.py` | Étiqueteur CRF |
| Figures | `tracer_types.py` | Synthèse et graphiques par type de bruit |
| | `tracer_figures.py` | Autres graphiques (profil d'erreurs, comparaison des modèles) |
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
# Types de bruit
python scripts/bruit_par_type.py
bash scripts/evaluer_types.sh            # environ 1 h 30 sur processeur

# Erreurs mesurées (les tables d'erreurs sont déjà dans ocr/)
python scripts/bruit_ocr_reel.py
python scripts/mesurer_cer.py
bash scripts/evaluer_bruit.sh

# Méthodes traditionnelles
python scripts/dictionnaire_lemmes.py
python scripts/crf_pos.py                # environ 11 min la première fois

# Synthèse et figures
python scripts/tracer_types.py
python scripts/tracer_figures.py
python scripts/courbe_apprentissage.py
```

## Références principales

- Camps J.-B., Clérice T., Duval F., Ing L., Kanaoka N., Pinche A. (2021). *Corpus and Models for Lemmatisation and POS-tagging of Old French*. [halshs-03353125](https://shs.hal.science/halshs-03353125)
- Manjavacas E., Kádár Á., Kestemont M. (2019). *Improving Lemmatization of Non-Standard Languages with Joint Learning*. NAACL 2019.
- Blouin B., Favre B., Auguste J. (2022). *Simulation d'erreurs d'OCR dans les systèmes de TAL pour le traitement de données anachroniques*. Atelier TAL-HN, TALN 2022.

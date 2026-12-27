#!/bin/bash
# evaluer_types.sh
# Évalue les modèles fro-v1 (lemme et POS) sur les versions bruitées
# « un type de bruit à la fois » créées par bruit_par_type.py.
# Mêmes commandes que evaluer_bruit.sh, pour que les résultats soient comparables.
# Si un résultat existe déjà, le fichier est sauté : on peut donc relancer
# le script après une interruption, il reprend là où il s'était arrêté.

MODELE_LEMME="models/fro-v1-lemma-lemma-best-2026_12_24-19_15_23.tar"
MODELE_POS="models/fro-v1-pos-POS-best-2026_12_25-11_39_58.tar"
TRAIN="fro-v1-data/train.tsv"
SORTIE="resultats/types"

mkdir -p "$SORTIE"

fichiers=(fro-v1-data/bruit-types/test-*.tsv)
total=${#fichiers[@]}
n=0

for fichier in "${fichiers[@]}"; do
    n=$((n + 1))
    nom=$(basename "$fichier" .tsv)
    echo "=== [$n/$total] $nom === $(date +%H:%M)"

    if [ ! -s "$SORTIE/fro-v1-lemma-$nom.txt" ]; then
        pie eval "$MODELE_LEMME" "$fichier" \
            --train_path "$TRAIN" --settings models/fro-v1-lemma.json \
            --device cpu --markdown > "$SORTIE/fro-v1-lemma-$nom.txt"
    fi

    if [ ! -s "$SORTIE/fro-v1-pos-$nom.txt" ]; then
        pie eval "$MODELE_POS" "$fichier" \
            --train_path "$TRAIN" --settings models/fro-v1-pos.json \
            --device cpu --markdown > "$SORTIE/fro-v1-pos-$nom.txt"
    fi
done

echo "Terminé : résultats dans $SORTIE/"

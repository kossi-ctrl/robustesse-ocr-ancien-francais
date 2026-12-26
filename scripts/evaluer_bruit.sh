#!/bin/bash
# evaluer_bruit.sh
# Évalue les modèles fro-v1 (lemme et POS) sur chaque fichier de test abîmé.
# Ici : seulement les fichiers de la méthode C (test-reel-*).

MODELE_LEMME="models/fro-v1-lemma-lemma-best-2026_12_24-19_15_23.tar"
MODELE_POS="models/fro-v1-pos-POS-best-2026_12_25-11_39_58.tar"
TRAIN="fro-v1-data/train.tsv"

mkdir -p resultats

for fichier in fro-v1-data/bruit/test-reel-*.tsv; do
    nom=$(basename "$fichier" .tsv)
    echo "=== $nom ==="

    pie eval "$MODELE_LEMME" "$fichier" \
        --train_path "$TRAIN" --settings models/fro-v1-lemma.json \
        --device cpu --markdown > "resultats/fro-v1-lemma-$nom.txt"

    pie eval "$MODELE_POS" "$fichier" \
        --train_path "$TRAIN" --settings models/fro-v1-pos.json \
        --device cpu --markdown > "resultats/fro-v1-pos-$nom.txt"
done

echo "Terminé."
# extraire_texte_ocr.py
# Transforme la page "texteBrut" de Gallica en texte brut, une ligne par paragraphe.
# Usage : python scripts/extraire_texte_ocr.py entree.html sortie.txt

import html
import re
import sys

chemin_entree = sys.argv[1]
chemin_sortie = sys.argv[2]

with open(chemin_entree, encoding="utf-8") as fichier:
    page = fichier.read()

# Tous les contenus entre <p> et </p>
paragraphes = re.findall(r"<p>(.*?)</p>", page, flags=re.DOTALL)

lignes = []
for paragraphe in paragraphes:
    texte = re.sub(r"<[^>]+>", "", paragraphe)  # enlève les balises restantes
    texte = html.unescape(texte)                # &amp; -> &, &#233; -> é...
    texte = " ".join(texte.split())             # espaces multiples -> une seule
    if texte:
        lignes.append(texte)

with open(chemin_sortie, "w", encoding="utf-8") as sortie:
    sortie.write("\n".join(lignes) + "\n")

print(f"{len(lignes)} lignes écrites dans {chemin_sortie}")
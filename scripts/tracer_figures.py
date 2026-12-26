"""
tracer_figures.py
Produit les figures en couleur de l'article :
  - figures/profil-erreurs.pdf    (figure 1 : erreurs mesurées sur les vrais OCR)
  - figures/exactitude-cer.pdf    (figure 3 : exactitude selon le CER)
  - figures/analyse-mots.pdf      (figure 4 : lemme et POS sur les mots les plus abîmés)
  - figures/comparaison-modeles.pdf (figure 2 : Pie, Camps et al. et méthodes traditionnelles)

Code couleur, le même dans tout l'article :
  - BLEU   = erreurs mesurées (méthode C)
  - ORANGE = bruit uniforme (méthode A)
  - VIOLET = lemmatisation
  - JAUNE  = étiquetage (POS)
  - GRIS   = référence / le reste
  - GRIS FONCÉ = méthodes traditionnelles (dictionnaire, CRF)

Utilisation (depuis ~/Desktop/projet-tal) :
    python scripts/tracer_figures.py
"""

import csv
import unicodedata
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ---------------------------------------------------------------
# Couleurs (palette vérifiée pour les daltoniens)
# ---------------------------------------------------------------
BLEU = "#257de0"     # méthode C (erreurs mesurées)
ORANGE = "#f47230"   # méthode A (bruit uniforme)
VIOLET = "#6a4ce2"   # lemme
JAUNE = "#f2a600"    # POS
GRIS = "#9e9e9e"
GRIS_CLAIR = "#e6e6e6"
GRIS_FONCE = "#4d4d4d"
TEXTE = "#191919"
TEXTE_2 = "#666666"

# ---------------------------------------------------------------
# Style général : grandes polices, peu de traits inutiles
# ---------------------------------------------------------------
plt.rcParams.update({
    "font.family": "serif",          # proche de la police de l'article
    "font.size": 11,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.edgecolor": TEXTE_2,
    "axes.labelcolor": TEXTE,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": TEXTE_2,
    "ytick.color": TEXTE_2,
    "legend.frameon": False,
    "pdf.fonttype": 42,              # texte sélectionnable dans le PDF
})

DOSSIER = Path("figures")
DOSSIER.mkdir(exist_ok=True)


def virgule(x, _pos=None):
    """Écrit les nombres à la française : 97,5 au lieu de 97.5."""
    texte = f"{x:g}"
    return texte.replace(".", ",")


def enregistrer(fig, nom):
    for extension in ("pdf", "png"):
        fig.savefig(DOSSIER / f"{nom}.{extension}", bbox_inches="tight", dpi=200)
    plt.close(fig)
    print(f"  -> figures/{nom}.pdf (+ .png)")


# ===============================================================
# FIGURE 1 : profil des erreurs mesurées sur les vrais OCR
# ===============================================================
def sans_accent(lettre):
    """Renvoie la lettre sans son diacritique : ï -> i, À -> A."""
    decomposee = unicodedata.normalize("NFD", lettre)
    return "".join(c for c in decomposee if not unicodedata.combining(c))


def a_un_accent(lettre):
    return lettre != "" and sans_accent(lettre) != lettre


def figure_profil(chemin_csv="ocr/confusions-total.csv", nb_barres=12):
    lignes = []
    with open(chemin_csv, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            type_erreur = ligne["type"]
            source = ligne["source"]
            cible = ligne["cible"]
            nombre = int(ligne["nombre"])

            # Étiquette lisible et catégorie (diacritique ou autre)
            if type_erreur == "remplacement":
                etiquette = f"{source} lu {cible}"
                diacritique = sans_accent(source) == sans_accent(cible)
            elif type_erreur == "ajout":
                etiquette = f"{cible} ajouté"
                diacritique = a_un_accent(cible)
            else:  # suppression
                etiquette = f"{source} supprimé"
                diacritique = a_un_accent(source)
            lignes.append((etiquette, nombre, diacritique))

    total = sum(n for _, n, _ in lignes)
    total_diacritiques = sum(n for _, n, d in lignes if d)
    part = 100 * total_diacritiques / total

    # Les erreurs les plus fréquentes, la plus fréquente en haut
    lignes.sort(key=lambda x: x[1], reverse=True)
    lignes = lignes[:nb_barres][::-1]

    etiquettes = [e for e, _, _ in lignes]
    nombres = [n for _, n, _ in lignes]
    couleurs = [BLEU if d else GRIS for _, _, d in lignes]

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    barres = ax.barh(etiquettes, nombres, color=couleurs, height=0.7)

    # Valeur au bout de chaque barre
    for barre, n in zip(barres, nombres):
        ax.text(barre.get_width() + 0.6, barre.get_y() + barre.get_height() / 2,
                str(n), va="center", fontsize=10, color=TEXTE)

    ax.set_xlabel("Nombre d'erreurs")
    ax.set_title(f"Les {nb_barres} erreurs les plus fréquentes ({total} erreurs au total)",
                 loc="left")
    ax.xaxis.grid(True, color=GRIS_CLAIR)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=TEXTE)

    # Légende : le bleu = diacritique
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=BLEU, label=f"Diacritique ({virgule(round(part))} % des erreurs)"),
                       Patch(color=GRIS, label="Autre erreur")],
              loc="lower right")
    enregistrer(fig, "profil-erreurs")


# ===============================================================
# FIGURE 3 : exactitude selon le CER (chiffres de resultats/synthese.csv)
# ===============================================================
CER = [0, 1, 2.5, 5, 10]
RESULTATS = {   # chiffres de resultats/synthese.csv, dictionnaire.csv et crf.csv
    "Lemmatisation": {
        "uniforme": [97.54, 95.73, 92.99, 88.53, 79.82],
        "mesure":   [97.54, 96.36, 94.61, 91.61, 85.52],
        "trad_nom": "Dictionnaire",
        "trad_uniforme": [90.00, 87.19, 83.12, 76.90, 66.02],
        "trad_mesure":   [90.00, 87.31, 83.36, 77.06, 65.95],
    },
    "Étiquetage (POS)": {
        "uniforme": [97.43, 96.24, 94.47, 91.31, 85.12],
        "mesure":   [97.43, 96.45, 94.88, 92.13, 86.23],
        "trad_nom": "CRF",
        "trad_uniforme": [96.50, 95.33, 93.55, 90.56, 84.83],
        "trad_mesure":   [96.50, 95.46, 93.87, 91.14, 85.49],
    },
}


def figure_exactitude():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)

    for ax, (tache, valeurs) in zip(axes, RESULTATS.items()):
        uni, mes = valeurs["uniforme"], valeurs["mesure"]

        # Zone du CER réellement mesuré sur nos deux OCR (0,15 à 0,68 %)
        ax.axvspan(0.15, 0.68, color=GRIS_CLAIR, zorder=0)
        ax.text(0.42, 60.6, "CER\nréel", ha="center", va="bottom", fontsize=9, color=TEXTE_2)

        # Méthode traditionnelle : gris foncé, traits fins
        ax.plot(CER, valeurs["trad_mesure"], color=GRIS_FONCE, linewidth=1.5, marker="o",
                markersize=5, label=f"{valeurs['trad_nom']}, erreurs mesurées")
        ax.plot(CER, valeurs["trad_uniforme"], color=GRIS_FONCE, linewidth=1.5, marker="s",
                markersize=5, linestyle="--", label=f"{valeurs['trad_nom']}, bruit uniforme")

        # Pie : couleurs, traits épais ; l'écart entre ses deux courbes en bleu clair
        ax.fill_between(CER, uni, mes, color=BLEU, alpha=0.12, linewidth=0)
        ax.plot(CER, mes, color=BLEU, linewidth=2.4, marker="o", markersize=7,
                label="Pie, erreurs mesurées (C)")
        ax.plot(CER, uni, color=ORANGE, linewidth=2.4, marker="s", markersize=7,
                label="Pie, bruit uniforme (A)")

        # Valeurs de Pie à 10 %
        for v, dy in ((mes[-1], 4), (uni[-1], -4)):
            ax.annotate(virgule(v), (10, v), xytext=(8, dy), textcoords="offset points",
                        va="center", fontsize=9.5, color=TEXTE)
        # Valeur de la méthode traditionnelle à 10 % (erreurs mesurées)
        if valeurs["trad_nom"] == "Dictionnaire":
            ax.annotate(virgule(valeurs["trad_mesure"][-1]), (10, valeurs["trad_mesure"][-1]),
                        xytext=(8, 0), textcoords="offset points", va="center",
                        fontsize=9.5, color=TEXTE)

        ecart = mes[-1] - uni[-1]
        ax.text(11.4, 100.5, f"Écart Pie (C − A) à 10 % :\n+{virgule(round(ecart, 1))} points",
                ha="right", va="top", fontsize=9.5, color=BLEU, fontweight="bold")

        ax.set_title(tache, loc="left")
        ax.set_xlabel("Taux d'erreur par caractère, CER (%)")
        ax.set_xticks(CER)
        ax.xaxis.set_major_formatter(FuncFormatter(virgule))
        ax.yaxis.set_major_formatter(FuncFormatter(virgule))
        ax.set_xlim(-0.3, 11.6)
        ax.set_ylim(60, 101)
        ax.yaxis.grid(True, color=GRIS_CLAIR)
        ax.set_axisbelow(True)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=9)

    axes[0].set_ylabel("Exactitude (%)")
    fig.tight_layout()
    enregistrer(fig, "exactitude-cer")


# ===============================================================
# FIGURE 4 : lemme et POS sur les mots les plus abîmés
# (chiffres de resultats/analyse-lemma-reel-cer10.txt et analyse-pos-reel-cer10.txt)
# ===============================================================
MOTS = [  # (mot, exactitude lemme, exactitude POS) sur les occurrences abîmées
    ("il", 65.05, 15.01), ("li", 53.46, 55.44), ("si", 51.66, 15.92),
    ("la", 8.71, 10.11), ("qui", 87.97, 15.98), ("et", 55.22, 35.48),
    ("l'", 12.86, 9.97), ("le", 10.32, 20.97), ("de", 21.12, 23.10),
    ("a", 73.78, 78.65), ("fait", 79.41, 89.08), ("cil", 47.23, 51.91),
    ("les", 11.69, 5.19), ("i", 81.94, 1.76), ("bien", 93.12, 77.98),
]


def figure_mots():
    mots = MOTS[::-1]                     # le mot le plus abîmé en haut
    noms = [f"« {m} »" for m, _, _ in mots]
    lemme = [l for _, l, _ in mots]
    pos = [p for _, _, p in mots]
    y = range(len(mots))
    h = 0.38

    fig, ax = plt.subplots(figsize=(7, 6.2))
    b1 = ax.barh([i + h / 2 for i in y], lemme, height=h, color=VIOLET, label="Lemmatisation")
    b2 = ax.barh([i - h / 2 for i in y], pos, height=h, color=JAUNE, label="Étiquetage (POS)")

    for barres in (b1, b2):
        for barre in barres:
            v = barre.get_width()
            ax.text(v + 1, barre.get_y() + barre.get_height() / 2, virgule(round(v)),
                    va="center", fontsize=8.5, color=TEXTE)

    ax.set_yticks(list(y))
    ax.set_yticklabels(noms, fontsize=11, color=TEXTE)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Exactitude sur les occurrences abîmées (%)")
    ax.set_title("Mots les plus souvent abîmés (erreurs mesurées, CER 10 %)", loc="left")
    ax.xaxis.grid(True, color=GRIS_CLAIR)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    enregistrer(fig, "analyse-mots")


# ===============================================================
# FIGURE 2 : comparaison des modèles sur le texte propre
# (remplace le tableau 1 de l'article)
# Pour le dictionnaire et le CRF : remplace None par les scores
# quand on les aura calculés, par ex. [93.10, 97.20, 40.50]
# ===============================================================
COMPARAISON = {
    "Lemmatisation": {
        "couleur": VIOLET,
        "Camps et al. (2021)": [97.66, 98.38, 69.01],
        "Pie (notre modèle)": [97.54, 98.27, 67.92],
        "Dictionnaire": [90.00, 91.90, 12.07],
    },
    "Étiquetage (POS)": {
        "couleur": JAUNE,
        "Camps et al. (2021)": [97.55, 97.88, 84.56],
        "Pie (notre modèle)": [97.43, 97.65, 88.35],
        "CRF": [96.50, 96.82, 83.28],
    },
}
GROUPES = ["Tous les mots", "Mots connus", "Mots inconnus"]


def figure_comparaison():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)

    for ax, (tache, donnees) in zip(axes, COMPARAISON.items()):
        couleur_pie = donnees["couleur"]
        modeles = [(nom, val) for nom, val in donnees.items() if nom != "couleur"]
        # Couleur de chaque modèle : gris = article de référence,
        # couleur de la tâche = notre Pie, gris foncé = méthode traditionnelle
        couleurs = [GRIS, couleur_pie, GRIS_FONCE]
        largeur = 0.26

        for i, (nom, valeurs) in enumerate(modeles):
            positions = [g + (i - 1) * largeur for g in range(len(GROUPES))]
            if valeurs is None:
                # Modèle pas encore évalué : on écrit « à venir » à sa place
                for x in positions:
                    ax.text(x, 3, "à venir", rotation=90, ha="center", va="bottom",
                            fontsize=8, color=TEXTE_2)
                ax.bar([0], [0], width=0, color=couleurs[i], label=nom + " (à venir)")
                continue
            barres = ax.bar(positions, valeurs, width=largeur - 0.03,
                            color=couleurs[i], label=nom)
            for barre, v in zip(barres, valeurs):
                ax.text(barre.get_x() + barre.get_width() / 2, v + 1,
                        virgule(round(v, 1)), ha="center", va="bottom",
                        fontsize=8, color=TEXTE)

        ax.set_title(tache, loc="left")
        ax.set_xticks(range(len(GROUPES)))
        ax.set_xticklabels(GROUPES, color=TEXTE)
        ax.tick_params(axis="x", length=0)
        ax.set_ylim(0, 108)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.yaxis.set_major_formatter(FuncFormatter(virgule))
        ax.yaxis.grid(True, color=GRIS_CLAIR)
        ax.set_axisbelow(True)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=1, fontsize=9)

    axes[0].set_ylabel("Exactitude (%)")
    fig.tight_layout()
    enregistrer(fig, "comparaison-modeles")


if __name__ == "__main__":
    print("Création des figures :")
    figure_profil()
    figure_exactitude()
    figure_mots()
    figure_comparaison()

"""
graphiques.py — Dessin des images PNG avec matplotlib

C'est le SEUL fichier qui utilise une bibliothèque externe (matplotlib).
Tout le reste du projet fonctionne sans.
Installation :  python -m pip install matplotlib
"""

import matplotlib
matplotlib.use("Agg")                  # dessiner dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt

import ordonnanceur
import memoire

COULEURS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3",
            "#937860", "#DA8BC3", "#8C8C8C", "#CCB974", "#64B5CD"]


def dessiner_gantt(processus, liste_resultats, chemin_image):
    """Un diagramme de Gantt par algorithme, les uns sous les autres.
    liste_resultats = [[nom_algorithme, gantt], ...]"""
    # Une couleur fixe par processus (P1 a toujours la même couleur)
    couleur = {}
    for i in range(len(processus)):
        couleur[processus[i]["nom"]] = COULEURS[i % len(COULEURS)]

    nb = len(liste_resultats)
    figure, axes = plt.subplots(nb, 1, figsize=(10, 1.5 * nb + 0.6), squeeze=False)

    for i in range(nb):
        nom_algo, gantt = liste_resultats[i]
        ax = axes[i][0]
        graduations = [0]
        for nom, debut, fin in gantt:
            largeur = fin - debut
            if nom == ordonnanceur.INACTIF:
                # CPU inactif : rectangle blanc hachuré
                ax.barh(0, largeur, left=debut, color="white", edgecolor="#999", hatch="//")
            else:
                ax.barh(0, largeur, left=debut, color=couleur[nom], edgecolor="black")
                ax.text(debut + largeur / 2, 0, nom, ha="center", va="center",
                        color="white", fontweight="bold", fontsize=9)
            graduations.append(fin)

        resultats = ordonnanceur.calculer_temps(processus, gantt)
        attente = ordonnanceur.moyenne(resultats, "attente")
        sejour = ordonnanceur.moyenne(resultats, "sejour")
        ax.set_title(f"{nom_algo} — attente moy. {attente:.2f}, séjour moy. {sejour:.2f}",
                     fontsize=10, loc="left")
        ax.set_xticks(graduations)
        ax.set_yticks([])
        ax.set_xlim(0, gantt[-1][2])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)

    figure.tight_layout()
    figure.savefig(chemin_image, dpi=150)
    plt.close(figure)
    return chemin_image


def dessiner_belady(chemin_image):
    """Nombre de défauts selon le nombre de cadres (2 chaînes de références)."""
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    graphes = [
        [memoire.REFERENCES_PAR_DEFAUT, "Chaîne de référence classique (20 réf.)"],
        [memoire.REFERENCES_BELADY, "Chaîne de Belady 1 2 3 4 1 2 5 1 2 3 4 5"],
    ]
    for i in range(2):
        references, titre = graphes[i]
        ax = axes[i]
        courbes = memoire.courbe_defauts(references, 7)
        marqueurs = {"FIFO": "o", "LRU": "s", "OPT": "D"}
        for algo in memoire.ALGORITHMES:
            ax.plot(range(1, 8), courbes[algo], marker=marqueurs[algo], label=algo)
        ax.set_xlabel("Nombre de cadres")
        ax.set_ylabel("Défauts de page")
        ax.set_title(titre, fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend()
    axes[1].annotate("anomalie de Belady\n(FIFO : 3 cadres → 9,\n4 cadres → 10)", xy=(4, 10),
                     xytext=(4.6, 11.2), arrowprops={"arrowstyle": "->"}, fontsize=8)
    figure.tight_layout()
    figure.savefig(chemin_image, dpi=150)
    plt.close(figure)
    return chemin_image


def dessiner_eat(chemin_image):
    """Courbe de l'EAT en fonction du taux de succès de la TLB."""
    pourcentages = list(range(0, 101))
    valeurs = []
    for p in pourcentages:
        valeurs.append(memoire.eat(p / 100))
    figure, ax = plt.subplots(figsize=(6.5, 3))
    ax.plot(pourcentages, valeurs)
    ax.set_xlabel("Taux de succès TLB (%)")
    ax.set_ylabel("EAT (ns)")
    ax.set_title("EAT = h(20+100) + (1−h)(20+200)", fontsize=10)
    ax.grid(alpha=0.3)
    figure.tight_layout()
    figure.savefig(chemin_image, dpi=150)
    plt.close(figure)
    return chemin_image

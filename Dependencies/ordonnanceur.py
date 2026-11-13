"""
ordonnanceur.py — Simulation de l'ordonnanceur de processus (CPU)

Un PROCESSUS est un simple dictionnaire :
    {"nom": "P1", "arrivee": 0, "duree": 8, "priorite": 3}
    - arrivee  : instant où il arrive dans la file des prêts
    - duree    : temps CPU dont il a besoin (burst/rafale)
    - priorite : plus le nombre est PETIT, plus il est prioritaire

Le résultat d'un algorithme d'ordonnancement est un DIAGRAMME DE GANTT : une liste de segments
    [["P1", 0, 8], ["P2", 8, 12], ["--", 12, 14], ...]
    ["P1", 0, 8]  signifie : P1 utilise le CPU de t=0 à t=8
    ["--", 12, 14] signifie : CPU inactif (aucun processus prêt)

Formules du cours :
    temps de séjour  = fin - arrivée
    temps d'attente  = séjour - durée
    temps de réponse = 1re exécution - arrivée
"""

# Jeu de processus utilisé pour la démo et le rapport
PROCESSUS_PAR_DEFAUT = [
    {"nom": "P1", "arrivee": 0, "duree": 8, "priorite": 3},
    {"nom": "P2", "arrivee": 0, "duree": 4, "priorite": 1},
    {"nom": "P3", "arrivee": 0, "duree": 9, "priorite": 4},
    {"nom": "P4", "arrivee": 0, "duree": 5, "priorite": 2},
    {"nom": "P5", "arrivee": 0, "duree": 2, "priorite": 5},
]

INACTIF = "--"   # nom utilisé dans le Gantt quand le CPU ne fait rien


# =============================================================================
#  Petites fonctions utiles
# =============================================================================
def nouveau_processus(nom, arrivee, duree, priorite=0):
    return {"nom": nom, "arrivee": arrivee, "duree": duree, "priorite": priorite}


def verifier(processus):
    """Refuse les données impossibles (liste vide, durée nulle, noms en double...)."""
    if len(processus) == 0:
        raise ValueError("La liste de processus est vide.")
    noms = []
    for p in processus:
        if p["duree"] <= 0 or p["arrivee"] < 0:
            raise ValueError(p["nom"] + " : la durée doit être > 0 et l'arrivée >= 0.")
        if p["nom"] in noms:
            raise ValueError("Deux processus portent le nom " + p["nom"] + ".")
        noms.append(p["nom"])


def date_arrivee(p):
    return p["arrivee"]


def trier_par_arrivee(processus):
    """Copie de la liste triée par date d'arrivée.
    (Le tri de Python est « stable » : à arrivée égale, l'ordre de saisie est gardé.)"""
    return sorted(processus, key=date_arrivee)


def ajouter_segment(gantt, nom, debut, fin):
    """Ajoute un segment au Gantt. Si c'est le même processus que le segment
    précédent et qu'il continue sans coupure, on prolonge ce segment."""
    if len(gantt) > 0 and gantt[-1][0] == nom and gantt[-1][2] == debut:
        gantt[-1][2] = fin
    else:
        gantt.append([nom, debut, fin])


# =============================================================================
#  FCFS, SJF et Priorité (non préemptifs)
#  Une fois élu, le processus garde le CPU jusqu'à la fin.
# =============================================================================
def non_preemptif(processus, critere):
    """critere = "arrivee" (FCFS), "duree" (SJF) ou "priorite".
    À chaque fois que le CPU est libre, on prend le processus prêt qui a
    la plus PETITE valeur pour ce critère."""
    verifier(processus)
    a_faire = trier_par_arrivee(processus)
    gantt = []
    t = 0

    while len(a_faire) > 0:
        # 1. Quels processus sont déjà arrivés ?
        prets = []
        for p in a_faire:
            if p["arrivee"] <= t:
                prets.append(p)

        # 2. Aucun : le CPU attend la prochaine arrivée
        if len(prets) == 0:
            prochaine = a_faire[0]["arrivee"]      # la liste est triée par arrivée
            ajouter_segment(gantt, INACTIF, t, prochaine)
            t = prochaine
            continue

        # 3. On choisit le meilleur. Avec "<" strict, en cas d'égalité on garde
        #    le premier de la liste, c'est-à-dire celui arrivé le plus tôt.
        choisi = prets[0]
        for p in prets:
            if p[critere] < choisi[critere]:
                choisi = p

        # 4. Il s'exécute jusqu'au bout
        ajouter_segment(gantt, choisi["nom"], t, t + choisi["duree"])
        t = t + choisi["duree"]
        a_faire.remove(choisi)

    return gantt


def fcfs(processus):
    """Premier arrivé, premier servi."""
    return non_preemptif(processus, "arrivee")


def sjf(processus):
    """Plus court d'abord (non préemptif)."""
    return non_preemptif(processus, "duree")


def priorite(processus):
    """Le processus prêt le plus prioritaire (plus petit nombre) d'abord."""
    return non_preemptif(processus, "priorite")


# =============================================================================
#  Round Robin (tourniquet) — le seul algorithme PRÉEMPTIF du projet :
#  à la fin de son quantum, le processus est interrompu et remis dans la file.
# =============================================================================
def round_robin(processus, quantum):
    """Chaque processus s'exécute au plus `quantum` unités, puis retourne en fin
    de file. Convention : les processus arrivés PENDANT le quantum entrent
    dans la file AVANT le processus qui vient d'être interrompu."""
    verifier(processus)
    if quantum <= 0:
        raise ValueError("Le quantum doit être > 0.")
    liste = trier_par_arrivee(processus)
    n = len(liste)

    reste = {}
    for p in liste:
        reste[p["nom"]] = p["duree"]

    file = []          # file des prêts : on prend au début, on ajoute à la fin
    prochain = 0       # indice dans `liste` du prochain processus qui va arriver
    gantt = []
    t = 0
    termines = 0

    while termines < n:
        # Faire entrer dans la file tous les processus arrivés à l'instant t
        while prochain < n and liste[prochain]["arrivee"] <= t:
            file.append(liste[prochain])
            prochain = prochain + 1

        # File vide : le CPU attend la prochaine arrivée
        if len(file) == 0:
            ajouter_segment(gantt, INACTIF, t, liste[prochain]["arrivee"])
            t = liste[prochain]["arrivee"]
            continue

        # On prend le premier de la file et on l'exécute au plus un quantum
        p = file.pop(0)
        temps = min(quantum, reste[p["nom"]])
        ajouter_segment(gantt, p["nom"], t, t + temps)
        t = t + temps
        reste[p["nom"]] = reste[p["nom"]] - temps

        # D'abord les nouveaux arrivés...
        while prochain < n and liste[prochain]["arrivee"] <= t:
            file.append(liste[prochain])
            prochain = prochain + 1
        # ...puis le processus interrompu, s'il n'a pas fini
        if reste[p["nom"]] > 0:
            file.append(p)
        else:
            termines = termines + 1

    return gantt


# =============================================================================
#  Calcul des temps
# =============================================================================
def calculer_temps(processus, gantt):
    """Pour chaque processus : fin, séjour, attente, réponse (lus dans le Gantt)."""
    resultats = []
    for p in processus:
        debut = None
        fin = 0
        for segment in gantt:
            nom, d, f = segment
            if nom == p["nom"]:
                if debut is None:
                    debut = d          # première fois qu'il obtient le CPU
                fin = f                # dernière fois qu'il le rend
        sejour = fin - p["arrivee"]
        resultats.append({
            "nom": p["nom"], "arrivee": p["arrivee"], "duree": p["duree"],
            "priorite": p["priorite"], "fin": fin, "sejour": sejour,
            "attente": sejour - p["duree"], "reponse": debut - p["arrivee"],
        })
    return resultats


def moyenne(resultats, cle):
    """Moyenne d'une colonne, ex. moyenne(resultats, "attente")."""
    total = 0
    for r in resultats:
        total = total + r[cle]
    return total / len(resultats)



def tous_les_algorithmes(processus, quantum=3):
    """Exécute les 4 algorithmes. Renvoie une liste de [nom_algorithme, gantt]."""
    return [
        ["FCFS", fcfs(processus)],
        ["SJF", sjf(processus)],
        ["Round Robin (q=" + str(quantum) + ")", round_robin(processus, quantum)],
        ["Priority", priorite(processus)],
    ]


# =============================================================================
#  Affichage en texte
# =============================================================================
def texte_gantt(gantt):
    """Diagramme de Gantt en texte, proportionnel aux durées :
        +--------------------+
        |   P1    |  P2 | P3 |
        +--------------------+
        0         8    12   21
    """
    largeur_unite = 3
    if gantt[-1][2] * 3 > 100:        # diagramme trop long : on le resserre
        largeur_unite = 2
    barre = "|"
    axe = "0"
    for segment in gantt:
        nom, debut, fin = segment
        largeur = max((fin - debut) * largeur_unite, len(nom) + 1)
        barre = barre + nom.center(largeur) + "|"
        axe = axe + str(fin).rjust(largeur + 1)
    bord = "+" + "-" * (len(barre) - 2) + "+"
    return bord + "\n" + barre + "\n" + bord + "\n" + axe


def texte_tableau(processus, gantt):
    """Tableau des temps de chaque processus + moyennes."""
    resultats = calculer_temps(processus, gantt)
    lignes = []
    entete = f"{'PID':<6}{'Arr':>5}{'Burst':>7}{'Prio':>6}{'Fin':>6}{'Séjour':>8}{'Attente':>9}{'Réponse':>9}"
    lignes.append(entete)
    lignes.append("-" * len(entete))
    for r in resultats:
        lignes.append(f"{r['nom']:<6}{r['arrivee']:>5}{r['duree']:>7}{r['priorite']:>6}{r['fin']:>6}"
                      f"{r['sejour']:>8}{r['attente']:>9}{r['reponse']:>9}")
    lignes.append("-" * len(entete))
    lignes.append(f"Temps d'attente moyen : {moyenne(resultats, 'attente'):.2f}")
    lignes.append(f"Temps de séjour moyen : {moyenne(resultats, 'sejour'):.2f}")
    lignes.append(f"Temps de réponse moyen: {moyenne(resultats, 'reponse'):.2f}")
    return "\n".join(lignes)


def texte_resultat(nom_algo, processus, gantt):
    """Titre + Gantt + tableau : c'est ce qu'affiche le menu."""
    return "=== " + nom_algo + " ===\n" + texte_gantt(gantt) + "\n\n" + texte_tableau(processus, gantt)


def texte_comparaison(processus, liste_resultats):
    """Tableau comparatif : une ligne par algorithme."""
    entete = f"{'Algorithme':<28}{'Attente moy.':>14}{'Séjour moy.':>14}{'Réponse moy.':>14}{'Ctx sw.':>9}"
    lignes = [entete, "-" * len(entete)]
    for nom_algo, gantt in liste_resultats:
        r = calculer_temps(processus, gantt)
        lignes.append(f"{nom_algo:<28}{moyenne(r, 'attente'):>14.2f}{moyenne(r, 'sejour'):>14.2f}"
                      f"{moyenne(r, 'reponse'):>14.2f}")
    return "\n".join(lignes)


def texte_processus(processus):
    lignes = [f"{'PID':<6}{'Arrivée':>8}{'Burst':>7}{'Priorité':>10}"]
    for p in processus:
        lignes.append(f"{p['nom']:<6}{p['arrivee']:>8}{p['duree']:>7}{p['priorite']:>10}")
    return "\n".join(lignes)

"""
main.py — Menu principal d'esinos et démos de soutenance

Utilisation :
    python main.py                 menu interactif
    python main.py demo sched      démo 1 : Gantt FCFS / SJF / RR
    python main.py demo mem        démo 2 : FIFO pas à pas, puis comparaison avec LRU
    python main.py demo fs         démo 3 : fichiers, répertoires, table des inodes
    python main.py demo all        les trois démos (ajouter --no-pause pour ne pas s'arrêter)
    python main.py report          écrit les résultats dans le dossier results/

Ce fichier ne fait QUE de l'affichage et de la saisie : tous les calculs sont
dans ordonnanceur.py, memoire.py et systeme_fichiers.py.
"""

import os
import sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "Dependencies"))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import ordonnanceur
import memoire
import systeme_fichiers
from systeme_fichiers import ErreurFS

DISQUE = "disk.img"
DOSSIER_RESULTATS = "results"
MESSAGE_MATPLOTLIB = ("Images PNG non générées : la bibliothèque matplotlib n'est pas installée.\n"
                      "Installez-la avec :  python -m pip install matplotlib")


# =============================================================================
#  Saisie et affichage
# =============================================================================
def titre(texte):
    print()
    print("=" * 70)
    print("  " + texte)
    print("=" * 70)


def demander(question, defaut=""):
    """Pose une question. Si l'utilisateur appuie juste sur Entrée, on renvoie `defaut`."""
    if defaut != "":
        question = question + " [" + defaut + "]"
    try:
        reponse = input(question + " : ").strip()
    except EOFError:                 # fin de l'entrée (ex. Ctrl+Z / Ctrl+D)
        reponse = ""
    if reponse == "":
        return defaut
    return reponse


def demander_entier(question, defaut, minimum=0):
    """Redemande tant que la réponse n'est pas un entier >= minimum."""
    while True:
        reponse = demander(question, str(defaut))
        if reponse.isdigit() and int(reponse) >= minimum:
            return int(reponse)
        print("  -> il faut un entier >= " + str(minimum) + ".")


def demander_liste(question, defaut):
    """Lit une liste d'entiers séparés par des espaces (ou des virgules)."""
    while True:
        texte_defaut = " ".join(str(x) for x in defaut)
        reponse = demander(question, texte_defaut).replace(",", " ")
        morceaux = reponse.split()
        if len(morceaux) > 0 and all(m.isdigit() for m in morceaux):
            return [int(m) for m in morceaux]
        print("  -> il faut des entiers séparés par des espaces.")


def pause(active=True):
    if active:
        try:
            input("   (Entrée pour continuer)")
        except EOFError:
            print()


# =============================================================================
#  1. Ordonnanceur
# =============================================================================
def saisir_processus():
    print("Saisie des processus (laisser vide pour garder le jeu par défaut).")
    reponse = demander("Nombre de processus")
    if not reponse.isdigit() or int(reponse) == 0:
        return list(ordonnanceur.PROCESSUS_PAR_DEFAUT)
    processus = []
    for i in range(int(reponse)):
        nom = "P" + str(i + 1)
        print("  Processus " + nom)
        arrivee = demander_entier("    arrivée", 0, 0)
        duree = demander_entier("    durée (burst)", 1, 1)
        priorite = demander_entier("    priorité (petit = prioritaire)", 0, 0)
        processus.append(ordonnanceur.nouveau_processus(nom, arrivee, duree, priorite))
    return processus


def menu_ordonnanceur():
    processus = list(ordonnanceur.PROCESSUS_PAR_DEFAUT)
    while True:
        titre("ORDONNANCEUR")
        print(ordonnanceur.texte_processus(processus))
        print("\n 1. FCFS   2. SJF   3. Round Robin   4. Priority")
        print(" 5. Comparer les 4 algorithmes (+ image PNG)")
        print(" 6. Saisir un nouveau jeu de processus   0. Retour")
        choix = demander("Choix", "0")

        if choix == "0":
            return
        if choix == "1":
            print(ordonnanceur.texte_resultat("FCFS", processus, ordonnanceur.fcfs(processus)))
        elif choix == "2":
            print(ordonnanceur.texte_resultat("SJF", processus, ordonnanceur.sjf(processus)))
        elif choix == "3":
            q = demander_entier("Quantum", 3, 1)
            print(ordonnanceur.texte_resultat("Round Robin (q=" + str(q) + ")", processus,
                                              ordonnanceur.round_robin(processus, q)))
        elif choix == "4":
            print(ordonnanceur.texte_resultat("Priority", processus, ordonnanceur.priorite(processus)))
        elif choix == "5":
            q = demander_entier("Quantum pour RR", 3, 1)
            resultats = ordonnanceur.tous_les_algorithmes(processus, q)
            for nom_algo, gantt in resultats:
                print("\n" + ordonnanceur.texte_resultat(nom_algo, processus, gantt))
            print("\n" + ordonnanceur.texte_comparaison(processus, resultats))
            os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
            try:
                import graphiques
                chemin = os.path.join(DOSSIER_RESULTATS, "gantt_comparaison.png")
                graphiques.dessiner_gantt(processus, resultats, chemin)
                print("\nImage enregistrée : " + chemin)
            except ImportError:
                print(MESSAGE_MATPLOTLIB)
        elif choix == "6":
            processus = saisir_processus()
        pause()


# =============================================================================
#  2. Mémoire
# =============================================================================
def remplacement_pas_a_pas(references, nb_cadres, algo, interactif):
    """Affiche chaque étape ; en mode interactif, s'arrête à chaque éviction."""
    etapes = memoire.simuler(references, nb_cadres, algo)
    print(f"\n{algo} — {nb_cadres} cadres — chaîne : {' '.join(str(r) for r in references)}\n")
    for i in range(len(etapes)):
        print(memoire.texte_etape(i + 1, etapes[i], algo))
        if interactif and etapes[i]["victime"] is not None:
            pause()
    print("\n" + memoire.texte_tableau(references, nb_cadres, algo, etapes))
    return etapes


def menu_memoire():
    references = list(memoire.REFERENCES_PAR_DEFAUT)
    nb_cadres = 3
    while True:
        titre("GESTIONNAIRE MÉMOIRE")
        print("Chaîne de références : " + " ".join(str(r) for r in references) +
              "   |   cadres : " + str(nb_cadres))
        print("\n 1. FIFO pas à pas   2. LRU pas à pas   3. Optimal pas à pas")
        print(" 4. Comparer FIFO / LRU / OPT")
        print(" 5. Courbe défauts = f(nb cadres) (anomalie de Belady)")
        print(" 6. Traduction d'adresses logique -> physique (TLB + table des pages)")
        print(" 7. Calculateur d'EAT")
        print(" 8. Changer la chaîne / le nombre de cadres   0. Retour")
        choix = demander("Choix", "0")

        try:
            if choix == "0":
                return
            if choix == "1":
                remplacement_pas_a_pas(references, nb_cadres, "FIFO", True)
            elif choix == "2":
                remplacement_pas_a_pas(references, nb_cadres, "LRU", True)
            elif choix == "3":
                remplacement_pas_a_pas(references, nb_cadres, "OPT", True)
            elif choix == "4":
                resume = []
                for algo in memoire.ALGORITHMES:
                    etapes = memoire.simuler(references, nb_cadres, algo)
                    print("\n" + memoire.texte_tableau(references, nb_cadres, algo, etapes))
                    resume.append(algo + " = " + str(memoire.nombre_defauts(etapes)) + " défauts")
                print("\nRésumé : " + " | ".join(resume))
            elif choix == "5":
                chaine = demander_liste("Chaîne", memoire.REFERENCES_BELADY)
                courbes = memoire.courbe_defauts(chaine, 7)
                ligne = f"\n{'Cadres':<8}"
                for n in range(1, 8):
                    ligne = ligne + f"{n:>5}"
                print(ligne)
                for algo in memoire.ALGORITHMES:
                    ligne = f"{algo:<8}"
                    for valeur in courbes[algo]:
                        ligne = ligne + f"{valeur:>5}"
                    print(ligne)
                fifo = courbes["FIFO"]
                for i in range(1, len(fifo)):
                    if fifo[i] > fifo[i - 1]:
                        print(f"=> Anomalie de Belady : FIFO fait plus de défauts avec {i + 1} cadres "
                              f"({fifo[i]}) qu'avec {i} cadres ({fifo[i - 1]}) !")
            elif choix == "6":
                taille_page = demander_entier("Taille de page (puissance de 2)", 256, 1)
                cadres = demander_entier("Nombre de cadres physiques", 4, 1)
                taille_tlb = demander_entier("Taille de la TLB", 2, 1)
                algo = demander("Remplacement (FIFO/LRU/OPT)", "LRU").upper()
                adresses = demander_liste("Adresses logiques", memoire.ADRESSES_PAR_DEFAUT)
                trad = memoire.traduire_adresses(adresses, taille_page, cadres, taille_tlb, algo)
                print("\n" + memoire.texte_traductions(trad))
                h = memoire.taux_tlb(trad)
                p = memoire.taux_defauts(trad)
                print(f"\nTaux de succès TLB = {h:.2%}  |  taux de défauts de page = {p:.2%}")
                print(f"EAT (TLB 20 ns, mémoire 100 ns) = {memoire.eat(h):.1f} ns")
                print(f"EAT avec défauts (8 ms/défaut)  = {memoire.eat_avec_defauts(h, p):,.0f} ns")
            elif choix == "7":
                h = float(demander("Taux de succès TLB (0..1)", "0.8"))
                t = float(demander("Temps d'accès TLB (ns)", "20"))
                m = float(demander("Temps d'accès mémoire (ns)", "100"))
                print(f"\nEAT = {h}x({t}+{m}) + {1 - h:.2f}x({t}+2x{m}) = {memoire.eat(h, t, m):.1f} ns")
                p = float(demander("Taux de défauts de page p (0 pour ignorer)", "0"))
                if p > 0:
                    d = float(demander("Temps de traitement d'un défaut (ns)", "8000000"))
                    print(f"EAT avec défauts = (1-p)xEAT + p x {d:.0f} = "
                          f"{memoire.eat_avec_defauts(h, p, t, m, d):,.1f} ns")
            elif choix == "8":
                references = demander_liste("Nouvelle chaîne de références", references)
                nb_cadres = demander_entier("Nombre de cadres", nb_cadres, 1)
        except ValueError as erreur:            # ex. : on a tapé "abc" au lieu d'un nombre
            print("Erreur : " + str(erreur))
        pause()


# =============================================================================
#  3. Système de fichiers (bonus)
# =============================================================================
def ouvrir_disque():
    """Ouvre disk.img, ou le (re)formate s'il n'existe pas ou n'est pas lisible."""
    if os.path.exists(DISQUE):
        try:
            return systeme_fichiers.SystemeFichiers(DISQUE)
        except ErreurFS as erreur:
            print("Erreur : " + str(erreur) + " -> nouveau formatage.")
    else:
        print("Aucun disque trouvé : formatage de '" + DISQUE + "'...")
    return systeme_fichiers.formater(DISQUE)


def menu_fichiers():
    fs = ouvrir_disque()       # ouvert une seule fois : le répertoire courant est conservé
    while True:
        titre("SYSTÈME DE FICHIERS (bonus)   —   répertoire courant : " + fs.pwd())
        print(fs.infos())
        print("\n Fichiers   : 1. ls   2. créer   3. lire (cat)   4. écrire / ajouter   5. supprimer (rm)")
        print(" Répertoires: 6. mkdir   7. cd   8. rmdir   9. arborescence (tree)")
        print(" Disque     : 10. table des inodes   11. carte des blocs   12. stat   13. formater")
        print(" 0. Retour        (chemins absolus /docs/a.txt ou relatifs a.txt, ../b)")
        choix = demander("Choix", "0")

        try:
            if choix == "0":
                return
            if choix == "1":
                liste = fs.ls(demander("Répertoire", "."))
                print(f"\n{'Nom':<24}{'Inode':>6}{'Taille':>8}")
                for nom, inode, taille in liste:
                    print(f"{nom:<24}{inode:>6}{taille:>8}")
                print(f"({len(liste)} entrée(s) ; les répertoires finissent par '/')")
            elif choix == "2":
                chemin = demander("Chemin du fichier")
                contenu = demander("Contenu (optionnel)")
                numero = fs.creer(chemin, contenu.encode())
                print(f"Fichier '{chemin}' créé (inode {numero}).")
            elif choix == "3":
                print("\n" + fs.lire(demander("Chemin du fichier")).decode("utf-8", errors="replace"))
            elif choix == "4":
                chemin = demander("Chemin du fichier")
                mode = demander("(r)emplacer ou (a)jouter", "r")
                contenu = demander("Contenu")
                fs.ecrire(chemin, contenu.encode(), ajouter=(mode == "a"))
                print("Écriture effectuée.")
            elif choix == "5":
                chemin = demander("Fichier à supprimer")
                fs.supprimer(chemin)
                print(f"'{chemin}' supprimé : inode et blocs libérés.")
            elif choix == "6":
                chemin = demander("Chemin du nouveau répertoire")
                numero = fs.mkdir(chemin)
                print(f"Répertoire '{chemin}' créé (inode {numero}, avec les entrées '.' et '..').")
            elif choix == "7":
                fs.cd(demander("Aller dans (/, .., chemin)", "/"))
                print("Répertoire courant : " + fs.pwd())
            elif choix == "8":
                chemin = demander("Répertoire à supprimer (doit être vide)")
                fs.rmdir(chemin)
                print(f"Répertoire '{chemin}' supprimé.")
            elif choix == "9":
                print("\n" + fs.arbre(demander("À partir de", "/")))
            elif choix == "10":
                print("\n" + fs.table_inodes())
            elif choix == "11":
                print("\n" + fs.carte_blocs())
            elif choix == "12":
                inode = fs.stat(demander("Chemin"))
                sorte = "répertoire" if inode["type"] == systeme_fichiers.REPERTOIRE else "fichier"
                directs = [b for b in inode["directs"] if b != 0]
                print(f"{sorte} : inode={inode['numero']} taille={inode['taille']} o "
                      f"directs={directs} indirect={inode['indirect'] or '-'}")
            elif choix == "13":
                if demander("Effacer tout le disque ? (oui/non)", "non") == "oui":
                    fs = systeme_fichiers.formater(DISQUE)
                    print("Disque formaté.")
        except ErreurFS as erreur:
            print("Erreur : " + str(erreur))
        pause()


# =============================================================================
#  Démos de soutenance
# =============================================================================
def demo_ordonnanceur(avec_pauses=True):
    titre("DÉMO 1 — Ordonnanceur : Gantt FCFS / SJF / RR (q=3)")
    processus = ordonnanceur.PROCESSUS_PAR_DEFAUT
    print(ordonnanceur.texte_processus(processus))
    resultats = [
        ["FCFS", ordonnanceur.fcfs(processus)],
        ["SJF", ordonnanceur.sjf(processus)],
        ["Round Robin (q=3)", ordonnanceur.round_robin(processus, 3)],
    ]
    for nom_algo, gantt in resultats:
        print("\n" + ordonnanceur.texte_resultat(nom_algo, processus, gantt))
        pause(avec_pauses)
    print("\n" + ordonnanceur.texte_comparaison(processus, resultats))


def demo_memoire(avec_pauses=True):
    titre("DÉMO 2 — Mémoire : éviction FIFO pas à pas, puis comparaison avec LRU")
    refs = memoire.REFERENCES_PAR_DEFAUT
    fifo = remplacement_pas_a_pas(refs, 3, "FIFO", avec_pauses)
    pause(avec_pauses)
    lru = memoire.simuler(refs, 3, "LRU")
    print("\n" + memoire.texte_tableau(refs, 3, "LRU", lru))
    opt = memoire.simuler(refs, 3, "OPT")
    print(f"\n=> FIFO : {memoire.nombre_defauts(fifo)} défauts | LRU : {memoire.nombre_defauts(lru)} "
          f"défauts | OPT (borne optimale) : {memoire.nombre_defauts(opt)} défauts")

def demo_fichiers(avec_pauses=True):
    titre("DÉMO 3 — Bonus : système de fichiers à inodes")
    fs = systeme_fichiers.formater(DISQUE)
    print(fs.infos())
    print("\n> create hello.txt")
    fs.creer("hello.txt", b"Bonjour depuis esinos !")
    print("> create notes.txt")
    fs.creer("notes.txt", b"Ordonnanceur, memoire, FS.\n" * 3)
    gros = bytes(range(256)) * 30          # 7680 octets = 15 blocs -> bloc d'indirection
    print(f"> create gros.bin ({len(gros)} octets -> 15 blocs : 12 directs + indirection)")
    fs.creer("gros.bin", gros)
    print("\n> ls")
    for nom, inode, taille in fs.ls():
        print(f"   {nom:<12} inode {inode:<3} {taille} o")
    print("\n> cat hello.txt\n   " + fs.lire("hello.txt").decode())
    print("\n> table des inodes\n" + fs.table_inodes())
    print("\n> carte des blocs\n" + fs.carte_blocs())
    pause(avec_pauses)

    print("\n> rm notes.txt")
    fs.supprimer("notes.txt")
    print("\n> table des inodes\n" + fs.table_inodes())
    print("\n> carte des blocs\n" + fs.carte_blocs())
    pause(avec_pauses)

    print("\n--- Répertoires ---")
    print("> mkdir docs")
    fs.mkdir("docs")
    print("> mkdir docs/cours")
    fs.mkdir("docs/cours")
    print("> create docs/cours/os.txt")
    fs.creer("docs/cours/os.txt", b"Ordonnancement et memoire")
    print("> cd docs/cours")
    fs.cd("docs/cours")
    print("> pwd\n   " + fs.pwd())
    print("> create ../todo.txt   (chemin relatif)")
    fs.creer("../todo.txt", b"Rendre le projet")
    print("> cat /docs/todo.txt\n   " + fs.lire("/docs/todo.txt").decode())
    print("> cd /")
    fs.cd("/")
    print("\n> tree\n" + fs.arbre())
    print("\n> table des inodes\n" + fs.table_inodes())
    print("\n> rmdir docs")
    try:
        fs.rmdir("docs")
    except ErreurFS as erreur:
        print("   Erreur : " + str(erreur) + "   (rmdir refuse un répertoire non vide)")

# =============================================================================
#  Résultats pour le rapport (option 5 / commande report)
# =============================================================================
def generer_resultats():
    os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
    textes = []

    processus = ordonnanceur.PROCESSUS_PAR_DEFAUT
    resultats = ordonnanceur.tous_les_algorithmes(processus, 3)
    for nom_algo, gantt in resultats:
        textes.append(ordonnanceur.texte_resultat(nom_algo, processus, gantt))
    textes.append(ordonnanceur.texte_comparaison(processus, resultats))

    refs = memoire.REFERENCES_PAR_DEFAUT
    for algo in memoire.ALGORITHMES:
        textes.append(memoire.texte_tableau(refs, 3, algo, memoire.simuler(refs, 3, algo)))
    textes.append("Courbe Belady : " + str(memoire.courbe_defauts(memoire.REFERENCES_BELADY, 7)))
    trad = memoire.traduire_adresses(memoire.ADRESSES_PAR_DEFAUT)
    textes.append(memoire.texte_traductions(trad))
    h = memoire.taux_tlb(trad)
    textes.append(f"TLB hit = {h:.2%}, EAT = {memoire.eat(h):.1f} ns")

    chemin_texte = os.path.join(DOSSIER_RESULTATS, "resultats.txt")
    with open(chemin_texte, "w", encoding="utf-8") as f:
        f.write("\n\n".join(textes) + "\n")

    try:
        import graphiques
        graphiques.dessiner_gantt(processus, resultats,
                                  os.path.join(DOSSIER_RESULTATS, "gantt_comparaison.png"))
        demo = [resultats[0], resultats[1], resultats[2]]          # FCFS, SJF, RR
        graphiques.dessiner_gantt(processus, demo,
                                  os.path.join(DOSSIER_RESULTATS, "gantt_fcfs_sjf_rr.png"))
        graphiques.dessiner_belady(os.path.join(DOSSIER_RESULTATS, "belady.png"))
        graphiques.dessiner_eat(os.path.join(DOSSIER_RESULTATS, "eat.png"))
        print("Résultats écrits dans " + DOSSIER_RESULTATS + "/ (resultats.txt + images PNG).")
    except ImportError:
        print("Résultats écrits dans " + chemin_texte + " (sans images).")
        print(MESSAGE_MATPLOTLIB)


# =============================================================================
#  Menu principal
# =============================================================================
BANNIERE = r"""
   ___  ___ (_)_ __   ___  ___
  / _ \/ __|| | '_ \ / _ \/ __|   Noyau de système d'exploitation simulé
 |  __/\__ \| | | | | (_) \__ \     ordonnanceur · mémoire · fichiers
  \___||___/|_|_| |_|\___/|___/
                                        BY TEAM "THE 3RD REICH-卐"
  """


def menu_principal():
    print(BANNIERE)
    while True:
        titre("MENU PRINCIPAL")
        print(" 1. Ordonnanceur de processus")
        print(" 2. Gestionnaire mémoire")
        print(" 3. Système de fichiers (bonus)")
        print(" 4. Démos de soutenance (1,2,3)")
        print(" 5. Générer les résultats pour le rapport")
        print(" 0. Quitter")
        choix = demander("Choix", "0")
        if choix == "1":
            menu_ordonnanceur()
        elif choix == "2":
            menu_memoire()
        elif choix == "3":
            menu_fichiers()
        elif choix == "4":
            demo_ordonnanceur()
            demo_memoire()
            demo_fichiers()

        elif choix == "5":
            generer_resultats()
        elif choix == "0":
            print("Arrêt du noyau. Au revoir !")
            return


def lancer(arguments):
    """Lit les arguments de la ligne de commande (python main.py demo fs ...)."""
    avec_pauses = "--no-pause" not in arguments
    if len(arguments) >= 2 and arguments[0] == "demo":
        quoi = arguments[1]
        if quoi == "sched" or quoi == "all":
            demo_ordonnanceur(avec_pauses)
        if quoi == "mem" or quoi == "all":
            demo_memoire(avec_pauses)
        if quoi == "fs" or quoi == "all":
            demo_fichiers(avec_pauses)
    elif len(arguments) >= 1 and arguments[0] == "report":
        generer_resultats()
    else:
        menu_principal()


if __name__ == "__main__":
    try:
        lancer(sys.argv[1:])
    except KeyboardInterrupt:
        print("\nInterrompu.")

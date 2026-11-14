#!/usr/bin/env python3
"""Génère report.pdf à partir des résultats RÉELS du code (les tableaux et
figures sont recalculés à chaque exécution, le rapport reste donc cohérent).

    python outils/rapport.py      (nécessite : python -m pip install matplotlib reportlab)

Modifiez AUTEURS / ETABLISSEMENT ci-dessous avant de générer la version finale.
"""
import io
import os
import sys
import contextlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "Dependencies"))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
os.chdir(ROOT)

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle, KeepTogether)

import ordonnanceur as ordo
import memoire as mem
import graphiques
import main as cli

# ------------------------------------------------------------------ à adapter
AUTEURS = "Prénom NOM"
ETABLISSEMENT = "Cours de Systèmes d'exploitation"
# ---------------------------------------------------------------------------

FIG = os.path.join(ROOT, "results")
os.makedirs(FIG, exist_ok=True)

# Polices DejaVu (gèrent les accents, →, ✓...) : on utilise celles fournies avec
# matplotlib, présentes sur Windows, macOS et Linux.
F = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
for name, file in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"),
                   ("DV-I", "DejaVuSans-Oblique.ttf"), ("DVM", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(F, file)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-B")

ss = getSampleStyleSheet()
VIOLET = colors.HexColor("#7B2D8E")
body = ParagraphStyle("body", parent=ss["Normal"], fontName="DV", fontSize=10, leading=14.5,
                      alignment=TA_JUSTIFY, spaceAfter=6)
h1 = ParagraphStyle("h1", parent=body, fontName="DV-B", fontSize=16, leading=20,
                    textColor=VIOLET, spaceBefore=10, spaceAfter=8, alignment=0)
h2 = ParagraphStyle("h2", parent=h1, fontSize=12.5, leading=16, spaceBefore=8, spaceAfter=5,
                    textColor=colors.black)
code = ParagraphStyle("code", fontName="DVM", fontSize=7.3, leading=9.2, backColor=colors.HexColor("#F4F4F6"),
                      borderPadding=5, spaceBefore=4, spaceAfter=10, leftIndent=4, rightIndent=4)
cap = ParagraphStyle("cap", parent=body, fontName="DV-I", fontSize=8.5, alignment=TA_CENTER,
                     textColor=colors.HexColor("#555"))
bullet = ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=4, spaceAfter=3)


def P(t): return Paragraph(t, body)
def B(items): return [Paragraph(i, bullet, bulletText="•") for i in items]
def C(t): return Preformatted(t, code)


cell = ParagraphStyle("cell", fontName="DV", fontSize=8.5, leading=10.5, alignment=TA_CENTER)
cell_l = ParagraphStyle("cell_l", parent=cell, alignment=0)
cell_h = ParagraphStyle("cell_h", parent=cell, fontName="DV-B")


def table(rows, widths=None, head=True):
    # Les cellules texte deviennent des Paragraph pour permettre le retour à la ligne
    wrapped = []
    for r, row in enumerate(rows):
        out = []
        for c, v in enumerate(row):
            st = cell_h if (head and r == 0) else (cell_l if c == 0 or c == len(row) - 1 and len(str(v)) > 30 else cell)
            out.append(Paragraph(str(v), st))
        wrapped.append(out)
    rows = wrapped
    t = Table(rows, colWidths=widths, hAlign="CENTER")
    st = [("FONT", (0, 0), (-1, -1), "DV", 8.5),
          ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BBB")),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("ALIGN", (1, 0), (-1, -1), "CENTER"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head:
        st += [("FONT", (0, 0), (-1, 0), "DV-B", 8.5),
               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDE3F1"))]
    t.setStyle(TableStyle(st))
    return t


def img(path, width_cm):
    from reportlab.lib.utils import ImageReader
    w, h = ImageReader(path).getSize()
    return Image(path, width=width_cm * cm, height=width_cm * cm * h / w)


def capture(fn, *a, **k) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*a, **k)
    return buf.getvalue()


def scenario_fichiers():
    """Scénario du système de fichiers affiché dans la section 4.4 du rapport."""
    sf = cli.systeme_fichiers
    fs = sf.formater(cli.DISQUE)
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

    print("\n> rm notes.txt")
    fs.supprimer("notes.txt")
    print("\n> table des inodes\n" + fs.table_inodes())
    print("\n> carte des blocs\n" + fs.carte_blocs())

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
    except sf.ErreurFS as erreur:
        print("   Erreur : " + str(erreur) + "   (rmdir refuse un répertoire non vide)")


# ------------------------------------------------------- calculs et figures
procs = ordo.PROCESSUS_PAR_DEFAUT
results = ordo.tous_les_algorithmes(procs, 3)          # [[nom, gantt], ...]
graphiques.dessiner_gantt(procs, results, f"{FIG}/gantt_comparaison.png")
graphiques.dessiner_belady(f"{FIG}/belady.png")
graphiques.dessiner_eat(f"{FIG}/eat.png")


def resume(nom, gantt):
    r = ordo.calculer_temps(procs, gantt)
    return {"nom": nom, "attente": ordo.moyenne(r, "attente"), "sejour": ordo.moyenne(r, "sejour"),
            "reponse": ordo.moyenne(r, "reponse")}


S = [resume(nom, gantt) for nom, gantt in results]

refs = mem.REFERENCES_PAR_DEFAUT
etapes = {a: mem.simuler(refs, 3, a) for a in mem.ALGORITHMES}
defauts = {a: mem.nombre_defauts(etapes[a]) for a in mem.ALGORITHMES}
fifo_steps = "\n".join(mem.texte_etape(i + 1, e, "FIFO") for i, e in enumerate(etapes["FIFO"]))
trad = mem.traduire_adresses(mem.ADRESSES_PAR_DEFAUT)
h_tlb = mem.taux_tlb(trad)
p_def = mem.taux_defauts(trad)
fs_demo = capture(scenario_fichiers)

# ----------------------------------------------------------------- document
story = []
story += [Spacer(1, 4 * cm),
          Paragraph("Projet 4 — <font name='DVM'>esinos</font>", ParagraphStyle("t", parent=h1, fontSize=26, leading=32, alignment=TA_CENTER)),
          Paragraph("Noyau de système d'exploitation simulé", ParagraphStyle("st", parent=h2, fontSize=16, alignment=TA_CENTER)),
          Spacer(1, 1 * cm),
          Paragraph("Ordonnanceur de processus · Gestionnaire mémoire · Mini système de fichiers (bonus)",
                    ParagraphStyle("s", parent=body, alignment=TA_CENTER)),
          Spacer(1, 4 * cm),
          Paragraph(f"<b>Réalisé par :</b> {AUTEURS}", ParagraphStyle("a", parent=body, alignment=TA_CENTER)),
          Paragraph(ETABLISSEMENT, ParagraphStyle("a2", parent=body, alignment=TA_CENTER)),
          Paragraph("Langage : Python 3 (bibliothèque standard ; matplotlib pour les figures)",
                    ParagraphStyle("a3", parent=body, alignment=TA_CENTER)),
          PageBreak()]

# 1. Introduction
story += [Paragraph("1. Introduction et objectifs", h1),
          P("Un système d'exploitation remplit trois fonctions centrales : partager le processeur entre "
            "les processus (<b>ordonnancement</b>), donner à chaque processus l'illusion d'un espace mémoire "
            "privé et contigu (<b>mémoire virtuelle</b>) et organiser les données persistantes sur disque "
            "(<b>système de fichiers</b>). Le projet <font name='DVM'>esinos</font> simule ces trois "
            "fonctions en espace utilisateur : aucun privilège n'est nécessaire, et chaque mécanisme est "
            "rendu observable (diagrammes de Gantt, trace pas à pas des cadres, table des inodes)."),
          P("Les quatre jalons du sujet sont couverts :"),
          *B(["<b>Ordonnanceur</b> : FCFS, SJF, Round Robin, Priority, diagrammes de Gantt ASCII et PNG, temps d'attente / de séjour / de réponse moyens.",
              "<b>Gestionnaire mémoire</b> : pagination, traduction adresse logique → physique, remplacement "
              "FIFO / LRU / Optimal, TLB et calcul de l'EAT.",
              "<b>Bonus</b> : système de fichiers à inodes (pointeurs directs + indirection simple) stocké "
              "dans un fichier-disque de 128 Kio.",
              "<b>Menu intégré</b> pour tester chaque module de façon interactive."]),
          Paragraph("1.1 Architecture du code", h2),
          C("esinos/\n"
            "├── main.py                  menu intégré + génération des résultats (python main.py report)\n"
            "├── Dependencies/\n"
            "│   ├── ordonnanceur.py      FCFS, SJF, RR, Priority ; Gantt texte ; calcul des temps\n"
            "│   ├── memoire.py           GestionnaireCadres (FIFO/LRU/OPT), simuler(), traduction + TLB, eat()\n"
            "│   └── systeme_fichiers.py  disque en blocs, bitmaps, inodes, répertoires, chemins\n"
            "├── Tools/\n"
            "│   ├── graphiques.py        images PNG (seul fichier qui utilise matplotlib)\n"
            "│   └── rapport.py           génération de ce rapport à partir des résultats réels\n"
            "└── tests/test_esinos.py     16 tests (valeurs de référence du cours)"),
          P("Le code a été écrit pour être lu par des débutants : uniquement des fonctions, des boucles, "
            "des listes et des dictionnaires (un processus est un dictionnaire, un diagramme de Gantt une "
            "liste de segments <font name='DVM'>[nom, début, fin]</font>), des noms en français et des "
            "commentaires à chaque étape. Les calculs sont séparés de l'affichage : "
            "<font name='DVM'>main.py</font> ne fait que lire les choix de l'utilisateur et afficher, ce "
            "qui permet de tester chaque module indépendamment."),
          PageBreak()]

# 2. Ordonnanceur
story += [Paragraph("2. Ordonnanceur de processus", h1),
          Paragraph("2.1 Notions", h2),
          P("Le processeur est attribué à un processus de la <i>file des prêts</i>. Un ordonnancement est "
            "<b>préemptif</b> si le système peut retirer le CPU à un processus avant la fin de sa rafale "
            "(arrivée d'un processus plus court ou plus prioritaire, fin du quantum). Pour chaque processus :"),
          C("temps de séjour  (turnaround) = date de fin          − date d'arrivée\n"
            "temps d'attente  (waiting)    = temps de séjour      − durée d'exécution (burst)\n"
            "temps de réponse (response)   = 1re date d'exécution − date d'arrivée"),
          table([["Algorithme", "Critère de choix", "Préemptif", "Remarque"],
                 ["FCFS", "date d'arrivée", "non", "simple ; effet convoi"],
                 ["SJF", "plus petite rafale", "non", "attente moyenne minimale (non préemptif)"],
                 ["RR", "file circulaire, quantum q", "oui", "bon temps de réponse ; dépend de q"],
                 ["Priority", "plus petite valeur de priorité", "non", "risque de famine (→ vieillissement)"]],
                [2.8 * cm, 4.4 * cm, 2.4 * cm, 5.8 * cm]),
          Paragraph("2.2 Implémentation", h2),
          P("Une seule fonction, <font name='DVM'>non_preemptif(critere)</font>, réalise trois algorithmes : "
            "à chaque fois que le CPU se libère, elle choisit le processus prêt qui a la plus petite valeur "
            "du critère (« arrivee » pour FCFS, « duree » pour SJF, « priorite » pour Priority) et "
            "l'exécute jusqu'au bout. Round Robin, seul algorithme préemptif, utilise une simple liste comme file ; par "
            "convention, les processus arrivés pendant un quantum sont ajoutés <i>avant</i> le processus "
            "interrompu. Quand aucun processus n'est prêt, un segment « -- » (CPU inactif) est ajouté. Les "
            "temps sont ensuite lus dans le Gantt par <font name='DVM'>calculer_temps()</font>."),
          Paragraph("2.3 Résultats", h2),
          P("Jeu de test (priorité : plus petit = plus prioritaire) :"),
          table([["PID", "Arrivée", "Burst", "Priorité"]] +
                [[p["nom"], p["arrivee"], p["duree"], p["priorite"]] for p in procs],
                [2 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm]),
          Spacer(1, 6),
          img(f"{FIG}/gantt_comparaison.png", 16.5),
          Paragraph("Figure 1 — Diagrammes de Gantt FCFS, SJF, Round Robin (q = 3) et Priority", cap),
          PageBreak(),
          C(ordo.texte_resultat(results[2][0], procs, results[2][1])),
          table([["Algorithme", "Attente moy.", "Séjour moy.", "Réponse moy."]] +
                [[r["nom"], f"{r['attente']:.2f}", f"{r['sejour']:.2f}",
                  f"{r['reponse']:.2f}", r] for r in S],
                [5 * cm, 2.4 * cm, 2.4 * cm, 2.6 * cm, 3.6 * cm]),
          Paragraph("Tableau 1 — Comparaison des algorithmes sur le même jeu", cap),
          Paragraph("2.4 Analyse", h2),
          *B([f"<b>SJF</b> donne la meilleure attente moyenne ({S[1]['attente']:.2f}) : favoriser les "
              "travaux courts réduit l'attente cumulée, comme le prévoit la théorie. Mais il exige de connaître la durée des rafales "
              "(en pratique estimée par moyenne exponentielle) et peut affamer les longs processus (P3).",
              f"<b>FCFS</b> ({S[0]['attente']:.2f}) souffre de l'effet convoi : P5, qui ne dure que "
              "2 unités, attend 20 unités derrière les longs processus.",
              f"<b>Round Robin</b> a la pire attente moyenne ({S[2]['attente']:.2f}) mais de loin le meilleur "
              f"temps de réponse ({S[2]['reponse']:.2f}) : chaque processus obtient vite "
              f"le CPU, ce qui convient aux systèmes interactifs.Un quantum trop petit multiplie ce surcoût ; trop "
              "grand, RR dégénère en FCFS.",
              "<b>Priority</b> respecte l'importance des processus : quand P1 libère le CPU à t = 8, P2 "
              "(priorité 1) passe devant tous les autres. Le processus le moins prioritaire (P5) termine en dernier : sans "
              "vieillissement (augmentation progressive de la priorité), il pourrait subir une famine."]),
          PageBreak()]

# 3. Mémoire
story += [Paragraph("3. Gestionnaire mémoire", h1),
          Paragraph("3.1 Pagination et traduction d'adresses", h2),
          P("L'espace logique d'un processus est découpé en <b>pages</b> de taille fixe ; la mémoire "
            "physique en <b>cadres</b> de même taille. La table des pages associe chaque page résidente à un "
            "cadre. Une adresse logique se décompose en numéro de page et déplacement :"),
          C("page   = adresse_logique  div  taille_page        adresse_physique = cadre × taille_page + offset\n"
            "offset = adresse_logique  mod  taille_page        ex. 612 = 2×256 + 100 → page 2, offset 100"),
          P("Si la page n'est pas résidente, il y a <b>défaut de page</b> : le système la charge depuis le "
            "disque dans un cadre libre, ou, si tous sont occupés, évince une <b>victime</b> choisie par la "
            "politique de remplacement. C'est le principe de la mémoire virtuelle : seule une partie des "
            "pages d'un processus est en mémoire, ce qui permet d'exécuter des programmes plus grands que la "
            "mémoire physique."),
          Paragraph("3.2 Politiques de remplacement", h2),
          *B(["<b>FIFO</b> : évince la page chargée depuis le plus longtemps (file). Simple mais aveugle à "
              "l'utilisation ; sujette à l'anomalie de Belady.",
              "<b>LRU</b> : évince la page utilisée le moins récemment (date du dernier accès). Bonne "
              "approximation de l'optimal grâce à la localité ; coûteuse en matériel réel.",
              "<b>Optimal (OPT)</b> : évince la page dont la prochaine utilisation est la plus lointaine. "
              "Irréalisable (connaissance du futur) mais sert de borne inférieure de comparaison."]),
          P("La classe <font name='DVM'>GestionnaireCadres</font> contient la liste des cadres, l'ordre "
            "de chargement (pour FIFO) et la date du dernier accès de chaque page (pour LRU). Sa méthode "
            "<font name='DVM'>acceder(page, futur)</font> traite les trois cas (page présente, cadre libre, "
            "éviction) et appelle <font name='DVM'>choisir_victime()</font>, qui applique la politique "
            "choisie. Elle est utilisée à la fois par la simulation de chaînes de références et par la "
            "traduction d'adresses."),
          Paragraph("3.3 Démonstration : éviction FIFO pas à pas (3 cadres)", h2),
          C(fifo_steps),
          C(mem.texte_tableau(refs, 3, "FIFO", etapes["FIFO"])),
          PageBreak(),
          Paragraph("3.4 Comparaison avec LRU et Optimal", h2),
          C(mem.texte_tableau(refs, 3, "LRU", etapes["LRU"])),
          C(mem.texte_tableau(refs, 3, "OPT", etapes["OPT"])),
          table([["Algorithme", "Défauts", "Succès", "Taux de défauts"]] +
                [[a, defauts[a], len(refs) - defauts[a], f"{defauts[a] / len(refs):.0%}"] for a in mem.ALGORITHMES],
                [4 * cm, 3 * cm, 3 * cm, 3.5 * cm]),
          Paragraph("Tableau 2 — Même chaîne, 3 cadres", cap),
          P(f"LRU ({defauts['LRU']} défauts) se rapproche de l'optimal ({defauts['OPT']}) car il exploite la "
            f"localité temporelle : les pages 0, 2 et 3, très réutilisées, restent en mémoire. FIFO "
            f"({defauts['FIFO']}) évince par exemple la page 0 à t=6 alors qu'elle est redemandée "
            "immédiatement après."),
          img(f"{FIG}/belady.png", 16.5),
          Paragraph("Figure 3 — Défauts de page en fonction du nombre de cadres", cap),
          P("À droite, l'<b>anomalie de Belady</b> : avec FIFO, passer de 3 à 4 cadres fait passer de 9 à 10 "
            "défauts. LRU et OPT sont des algorithmes « à pile » (l'ensemble des pages résidentes avec n "
            "cadres est inclus dans celui avec n+1) : ils ne présentent jamais cette anomalie."),
          PageBreak(),
          Paragraph("3.5 TLB et temps d'accès effectif (EAT)", h2),
          P("Consulter la table des pages en mémoire double le coût de chaque accès. La <b>TLB</b> "
            "(Translation Lookaside Buffer) est un petit cache associatif des traductions récentes. "
            "La MMU simulée (page de 256 o, 4 cadres, TLB de 2 entrées en LRU, remplacement LRU) suit le "
            "chemin : TLB → table des pages → défaut de page. Lorsqu'une page est évincée, son entrée est "
            "invalidée dans la table des pages <i>et</i> dans la TLB."),
          C(mem.texte_traductions(trad)),
          P(f"Sur cette trace : taux de succès TLB h = {h_tlb:.1%}, taux de défauts "
            f"p = {p_def:.1%}. On y observe les quatre cas : TLB hit, TLB miss résolu par la "
            "table des pages, défaut avec cadre libre et défaut avec éviction."),
          C("EAT = h × (t_TLB + t_mém) + (1 − h) × (t_TLB + 2 × t_mém)\n"
            f"    = {h_tlb:.3f} × 120 + {1 - h_tlb:.3f} × 220 = {mem.eat(h_tlb):.1f} ns"
            "      (t_TLB = 20 ns, t_mém = 100 ns)\n\n"
            "Exemples : h = 80 % → 140 ns ; h = 98 % → 122 ns (seulement 22 % de plus qu'un accès direct)\n\n"
            "Avec défauts de page :  EAT' = (1 − p) × EAT + p × t_défaut  (t_défaut ≈ 8 ms)\n"
            f"p = 0,1 % et h = 98 % → EAT' = {mem.eat_avec_defauts(0.98, 0.001):,.0f} ns".replace(",", " ")),
          img(f"{FIG}/eat.png", 11),
          Paragraph("Figure 4 — EAT en fonction du taux de succès TLB", cap),
          P("Un défaut de page coûte environ 80 000 fois un accès mémoire : même un taux de 0,1 % "
            "multiplie l'EAT par plus de 60. D'où l'importance d'une bonne politique de remplacement "
            "et de la localité des programmes."),
          PageBreak()]

# 4. FS
story += [Paragraph("4. Bonus : mini système de fichiers à inodes", h1),
          Paragraph("4.1 Organisation du disque", h2),
          P("Le disque est un fichier ordinaire <font name='DVM'>disk.img</font> de 256 blocs de 512 octets. "
            "Toutes les opérations passent par <font name='DVM'>lire_bloc</font> / "
            "<font name='DVM'>ecrire_bloc</font>, comme un pilote de périphérique bloc ; les structures sont "
            "sérialisées avec <font name='DVM'>struct</font>, ce qui rend le disque persistant entre deux "
            "exécutions."),
          table([["Blocs", "Contenu"],
                 ["0", "Superbloc : signature « ESF2 » qui permet de reconnaître un disque esinos"],
                 ["1", "Bitmap des blocs libres + bitmap des inodes libres"],
                 ["2 – 9", "Table des inodes : 64 inodes × 64 octets"],
                 ["10 – 255", "Blocs de données (allocation first-fit)"]],
                [2.5 * cm, 13 * cm]),
          Spacer(1, 6),
          P("Un <b>inode</b> (64 octets = 16 entiers de 4 octets) décrit un fichier : type, taille, "
            "<b>12 pointeurs directs</b> et <b>1 pointeur d'indirection simple</b> (bloc contenant 128 "
            "numéros de blocs de 4 octets). Taille maximale : (12 + 128) × 512 = 71 680 octets. Le nom n'est pas "
            "dans l'inode : il est dans le <b>répertoire</b> qui contient le fichier."),
          Paragraph("4.2 Répertoires et chemins", h2),
          P("Un répertoire est lui aussi un inode (type <i>dir</i>), dont les blocs de données contiennent "
            "des entrées de 32 octets : nom sur 28 octets + numéro d'inode. Comme sous Unix, chaque "
            "répertoire contient deux entrées spéciales : <font name='DVM'>.</font> (lui-même) et "
            "<font name='DVM'>..</font> (son parent ; pour la racine, l'inode 0 lui-même). Un répertoire "
            "peut contenir d'autres répertoires : on obtient une <b>arborescence</b>."),
          P("La <b>résolution d'un chemin</b> (fonction <font name='DVM'>trouver()</font>, équivalent de <font name='DVM'>namei()</font> sous Unix) part "
            "de la racine pour un chemin absolu (<font name='DVM'>/docs/cours/os.txt</font>) ou du "
            "<b>répertoire courant</b> pour un chemin relatif (<font name='DVM'>../todo.txt</font>), puis "
            "cherche chaque composant dans le répertoire précédent. <font name='DVM'>pwd</font> fait le "
            "chemin inverse : il remonte les entrées <font name='DVM'>..</font> jusqu'à la racine."),
          Paragraph("4.3 Opérations", h2),
          *B(["<b>create</b> : résout le répertoire parent, alloue un inode libre (bitmap), ajoute l'entrée "
              "dans le parent, écrit les données.",
              "<b>mkdir</b> : alloue un inode de type répertoire et y écrit les entrées « . » et « .. » ; "
              "<b>cd</b> change le répertoire courant ; <b>rmdir</b> refuse un répertoire non vide, la "
              "racine et le répertoire courant ; <b>tree</b> parcourt l'arborescence récursivement.",
              "<b>write / read</b> : découpe les données en blocs, alloue les blocs (directs puis indirects), "
              "met à jour la taille ; la lecture parcourt la liste des blocs et tronque à la taille.",
              "<b>delete</b> : libère les blocs de données, le bloc d'indirection et l'inode, puis retire "
              "l'entrée du répertoire. Les blocs libérés sont réutilisés par les créations suivantes.",
              "Gestion d'erreurs : nom en double, fichier introuvable, disque plein, table d'inodes pleine "
              "(état cohérent conservé)."]),
          Paragraph("4.4 Démonstration", h2),
          C(fs_demo.strip()),
          P("Le fichier <font name='DVM'>gros.bin</font> (15 blocs) utilise ses 12 pointeurs directs puis "
            "le bloc d'indirection. Après suppression de <font name='DVM'>notes.txt</font>, l'inode 2 et "
            "le bloc 12 apparaissent libres (« . ») : ils sont ensuite réalloués au répertoire "
            "<font name='DVM'>docs</font> créé juste après. Le fichier <font name='DVM'>todo.txt</font> est créé "
            "avec un chemin relatif depuis <font name='DVM'>/docs/cours</font>."),
          Spacer(1, 8)]

# 5. Tests + conclusion
story += [Paragraph("5. Validation", h1),
          P("Le fichier <font name='DVM'>tests/test_esinos.py</font> (16 tests, "
            "<font name='DVM'>python tests/test_esinos.py</font>) vérifie les résultats sur les "
            "exemples classiques du cours :"),
          table([["Test", "Attendu", "Obtenu"],
                 ["FCFS 24/3/3 (effet convoi)", "attente moy. 17", "17 ✓"],
                 ["SJF 6/8/7/3", "attente moy. 7", "7 ✓"],
                 ["RR q=4 sur 24/3/3", "attente moy. 5,67", "5,67 ✓"],
                 ["Priority 10/1/2/1/5", "attente moy. 8,2", "8,2 ✓"],
                 ["FIFO / LRU / OPT, 3 cadres", "15 / 12 / 9 défauts", "15 / 12 / 9 ✓"],
                 ["Belady FIFO 3 vs 4 cadres", "9 puis 10 défauts", "9 / 10 ✓"],
                 ["EAT h=0,8 et h=0,98", "140 ns / 122 ns", "140 / 122 ✓"],
                 ["FS : création, lecture, suppression, indirection, persistance, disque plein", "—", "✓"],
                 ["FS : mkdir, cd, pwd, chemins relatifs, règles de rmdir", "—", "✓"]],
                [8 * cm, 4 * cm, 3.5 * cm]),
          P("Des invariants sont aussi testés pour tous les algorithmes : le CPU est occupé exactement "
            "Σ burst unités de temps et aucun temps d'attente n'est négatif ; OPT n'est jamais battu par "
            "FIFO ou LRU."),
          Paragraph("6. Limites et améliorations possibles", h1),
          *B(["Ordonnanceur : pas de coût de changement de contexte ni de rafales d'E/S ; ajouter le "
              "vieillissement et les files multiniveaux (MLFQ).",
              "Mémoire : une seule table des pages (un processus) ; ajouter l'algorithme de l'horloge "
              "(seconde chance), plusieurs processus et le modèle de l'ensemble de travail.",
              "Fichiers : ajouter les liens (durs et symboliques), le renommage / déplacement, les droits "
              "d'accès (rwx), la double indirection et une journalisation pour la cohérence après une panne."]),
          Paragraph("7. Conclusion", h1),
          P("<font name='DVM'>esinos</font> rend concrets les mécanismes fondamentaux d'un noyau. Les "
            "expériences confirment la théorie : SJF minimise l'attente quand RR optimise la réactivité ; "
            "LRU approche l'algorithme optimal grâce à la localité, tandis que FIFO peut se dégrader en ajoutant "
            "de la mémoire (Belady) ; la TLB rend la pagination presque gratuite, alors qu'un défaut de page est "
            "extrêmement coûteux. Le système de fichiers montre comment des inodes, des bitmaps et des "
            "pointeurs de blocs suffisent à stocker durablement des fichiers sur un simple tableau de blocs."),
          ]


def footer(c, d):
    if d.page > 1:
        c.setFont("DV", 8); c.setFillColor(colors.grey)
        c.drawString(2 * cm, 1.2 * cm, "esinos — Noyau de système d'exploitation simulé")
        c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"{d.page}")


doc = SimpleDocTemplate(os.path.join(ROOT, "report.pdf"), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                        topMargin=1.8 * cm, bottomMargin=1.8 * cm, title="esinos — rapport",
                        author=AUTEURS)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
if os.path.exists(cli.DISQUE):
    os.remove(cli.DISQUE)
print("report.pdf généré.")

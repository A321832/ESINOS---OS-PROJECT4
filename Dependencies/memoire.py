"""
memoire.py — Simulation du gestionnaire mémoire (mémoire virtuelle paginée)

Vocabulaire :
    page   : morceau de taille fixe de la mémoire LOGIQUE d'un processus
    cadre  : morceau de même taille de la mémoire PHYSIQUE (RAM)
    défaut de page : la page demandée n'est dans aucun cadre -> il faut la
                     charger depuis le disque, et si tous les cadres sont
                     pleins, chasser une page (la "victime").

Contenu du fichier :
    1. GestionnaireCadres : les cadres + le choix de la victime (FIFO, LRU, OPT)
    2. simuler()          : passe une chaîne de références, étape par étape
    3. traduire_adresses(): adresse logique -> physique avec TLB (la MMU)
    4. eat()              : temps d'accès effectif
"""

# Chaînes de références utilisées pour la démo
REFERENCES_PAR_DEFAUT = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
REFERENCES_BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
ADRESSES_PAR_DEFAUT = [100, 120, 300, 140, 612, 630, 310, 1030, 1050, 700,
                       2050, 2060, 160, 320, 3000, 3010, 110]

ALGORITHMES = ["FIFO", "LRU", "OPT"]


# =============================================================================
#  1. Les cadres et le choix de la victime
# =============================================================================
class GestionnaireCadres:
    """Mémoire physique de `nb_cadres` cadres.

    - FIFO : on chasse la page chargée depuis le plus longtemps
    - LRU  : on chasse la page utilisée il y a le plus longtemps
    - OPT  : on chasse la page qui sera réutilisée le plus tard (ou jamais).
             Il faut connaître le futur : impossible en vrai, mais c'est
             la meilleure solution possible, on s'en sert pour comparer.
    """

    def __init__(self, nb_cadres, algo):
        if algo not in ALGORITHMES:
            raise ValueError("Algorithme inconnu : " + str(algo))
        if nb_cadres <= 0:
            raise ValueError("Le nombre de cadres doit être > 0.")
        self.algo = algo
        self.cadres = [None] * nb_cadres  # cadres[i] = page dans le cadre i (None = libre)
        self.ordre_chargement = []        # pages dans l'ordre où elles ont été chargées
        self.dernier_acces = {}           # page -> instant de son dernier accès
        self.horloge = 0                  # compte les accès

    def acceder(self, page, futur):
        """Accès à `page`. `futur` = liste des pages demandées ensuite (pour OPT).
        Renvoie (defaut, numero_du_cadre, victime)."""
        self.horloge = self.horloge + 1

        # Cas 1 : la page est déjà en mémoire -> pas de défaut
        if page in self.cadres:
            self.dernier_acces[page] = self.horloge
            return False, self.cadres.index(page), None

        # Cas 2 : défaut de page. Y a-t-il un cadre libre ?
        victime = None
        if None in self.cadres:
            cadre = self.cadres.index(None)
        else:
            # Cas 3 : tout est plein -> on chasse une victime
            victime = self.choisir_victime(futur)
            cadre = self.cadres.index(victime)
            self.ordre_chargement.remove(victime)

        self.cadres[cadre] = page
        self.ordre_chargement.append(page)
        self.dernier_acces[page] = self.horloge
        return True, cadre, victime

    def choisir_victime(self, futur):
        if self.algo == "FIFO":
            return self.ordre_chargement[0]          # la plus ancienne

        if self.algo == "LRU":
            victime = None
            for page in self.cadres:
                if victime is None or self.dernier_acces[page] < self.dernier_acces[victime]:
                    victime = page
            return victime

        # OPT. On parcourt les pages de la plus ancienne à la plus récente.
        # Une page qui ne sera plus jamais utilisée est la victime idéale.
        victime = None
        distance_max = -1
        for page in self.ordre_chargement:
            if page not in futur:
                return page
            distance = futur.index(page)            # dans combien d'accès elle revient
            if distance > distance_max:
                distance_max = distance
                victime = page
        return victime


# =============================================================================
#  2. Simulation d'une chaîne de références
# =============================================================================
def simuler(references, nb_cadres, algo):
    """Renvoie la liste des étapes. Chaque étape est un dictionnaire :
    {"page": 3, "cadres": [7, 3, 1], "defaut": True, "victime": 0}"""
    memoire = GestionnaireCadres(nb_cadres, algo)
    etapes = []
    for i in range(len(references)):
        page = references[i]
        futur = references[i + 1:]
        defaut, cadre, victime = memoire.acceder(page, futur)
        etapes.append({
            "page": page,
            "cadres": list(memoire.cadres),   # copie de l'état APRÈS l'accès
            "defaut": defaut,
            "victime": victime,
        })
    return etapes


def nombre_defauts(etapes):
    total = 0
    for e in etapes:
        if e["defaut"]:
            total = total + 1
    return total


def texte_etape(numero, etape, algo):
    """Une ligne de l'affichage pas à pas."""
    cases = ""
    for page in etape["cadres"]:
        if page is None:
            cases = cases + "[ .] "
        else:
            cases = cases + f"[{page:>2}] "
    if not etape["defaut"]:
        message = "succès (page déjà présente)"
    elif etape["victime"] is None:
        message = "DÉFAUT -> chargée dans un cadre libre"
    else:
        message = f"DÉFAUT -> éviction de la page {etape['victime']} ({algo})"
    return f"t={numero:>2}  réf {etape['page']:>2} : {cases} {message}"


def texte_tableau(references, nb_cadres, algo, etapes):
    """Tableau du cours : une colonne par référence, une ligne par cadre.
    Les colonnes sans défaut restent vides, une * marque les défauts."""
    lignes = []
    ligne = "Réf   "
    for page in references:
        ligne = ligne + f"{page:>3}"
    lignes.append(ligne)
    lignes.append("-" * len(ligne))

    for c in range(nb_cadres):
        ligne = f"C{c:<5}"
        for e in etapes:
            if e["defaut"] and e["cadres"][c] is not None:
                ligne = ligne + f"{e['cadres'][c]:>3}"
            else:
                ligne = ligne + "   "
        lignes.append(ligne)

    ligne = "Déf.  "
    for e in etapes:
        if e["defaut"]:
            ligne = ligne + "  *"
        else:
            ligne = ligne + "   "
    lignes.append(ligne)

    nb = nombre_defauts(etapes)
    taux = nb / len(references)
    lignes.append(f"\n{algo} avec {nb_cadres} cadres : {nb} défauts de page "
                  f"sur {len(references)} références (taux = {taux:.0%})")
    return "\n".join(lignes)


def courbe_defauts(references, max_cadres=7):
    """Nombre de défauts pour 1, 2, ..., max_cadres cadres, pour chaque algorithme.
    Sert à observer l'anomalie de Belady (FIFO peut faire PLUS de défauts
    avec PLUS de cadres)."""
    courbes = {}
    for algo in ALGORITHMES:
        courbes[algo] = []
        for n in range(1, max_cadres + 1):
            courbes[algo].append(nombre_defauts(simuler(references, n, algo)))
    return courbes


# =============================================================================
#  3. MMU : traduction adresse logique -> adresse physique, avec TLB
# =============================================================================
def est_puissance_de_2(n):
    if n <= 0:
        return False
    while n % 2 == 0:
        n = n // 2
    return n == 1


def traduire_adresses(adresses, taille_page=256, nb_cadres=4, taille_tlb=2,
                      algo="LRU", nb_pages_virtuelles=16):
    """Traduit chaque adresse logique. Pour chaque adresse :
        page   = adresse // taille_page        (division entière)
        offset = adresse %  taille_page        (reste)
        1. on cherche la page dans la TLB (petit cache rapide)
        2. sinon on regarde la table des pages
        3. si la page n'est pas en mémoire : DÉFAUT DE PAGE -> on la charge
        adresse physique = cadre * taille_page + offset
    Renvoie la liste des traductions (une par adresse)."""
    if not est_puissance_de_2(taille_page):
        raise ValueError("La taille de page doit être une puissance de 2.")

    memoire = GestionnaireCadres(nb_cadres, algo)
    tlb = []            # liste de [page, cadre] ; la plus récemment utilisée à la FIN
    table_pages = {}    # page -> cadre, pour les pages présentes en mémoire
    pages = []
    for a in adresses:
        pages.append(a // taille_page)

    traductions = []
    for i in range(len(adresses)):
        adresse = adresses[i]
        if adresse < 0 or adresse >= taille_page * nb_pages_virtuelles:
            raise ValueError(f"Adresse {adresse} hors de l'espace virtuel.")
        page = adresse // taille_page
        offset = adresse % taille_page
        futur = pages[i + 1:]
        defaut = False
        victime = None

        # 1. Recherche dans la TLB
        entree = None
        for e in tlb:
            if e[0] == page:
                entree = e

        if entree is not None:                       # TLB hit
            tlb_trouve = True
            cadre = entree[1]
            tlb.remove(entree)
            tlb.append(entree)                       # devient la plus récente
            memoire.acceder(page, futur)             # met à jour la date (LRU)
        else:                                        # TLB miss
            tlb_trouve = False
            # 2-3. table des pages ; en cas de défaut la page est chargée
            defaut, cadre, victime = memoire.acceder(page, futur)
            if victime is not None:
                # la victime n'est plus en mémoire : on l'efface de la table
                # des pages ET de la TLB
                del table_pages[victime]
                for e in tlb:
                    if e[0] == victime:
                        tlb.remove(e)
                        break
            table_pages[page] = cadre
            tlb.append([page, cadre])
            if len(tlb) > taille_tlb:
                tlb.pop(0)                           # on retire la moins récente

        traductions.append({
            "logique": adresse, "page": page, "offset": offset,
            "tlb": tlb_trouve, "defaut": defaut, "cadre": cadre,
            "physique": cadre * taille_page + offset, "victime": victime,
        })
    return traductions


def taux_tlb(traductions):
    total = 0
    for t in traductions:
        if t["tlb"]:
            total = total + 1
    return total / len(traductions)


def taux_defauts(traductions):
    total = 0
    for t in traductions:
        if t["defaut"]:
            total = total + 1
    return total / len(traductions)


def texte_traductions(traductions):
    entete = f"{'Logique':>8}{'Page':>6}{'Offset':>8}{'TLB':>6}{'Défaut':>8}{'Cadre':>7}{'Physique':>10}  Victime"
    lignes = [entete, "-" * len(entete)]
    for t in traductions:
        tlb = "hit" if t["tlb"] else "miss"
        defaut = "oui" if t["defaut"] else "non"
        victime = "" if t["victime"] is None else str(t["victime"])
        lignes.append(f"{t['logique']:>8}{t['page']:>6}{t['offset']:>8}{tlb:>6}{defaut:>8}"
                      f"{t['cadre']:>7}{t['physique']:>10}  {victime}")
    return "\n".join(lignes)


# =============================================================================
#  4. Temps d'accès effectif (EAT)
# =============================================================================
def eat(taux_succes, temps_tlb=20, temps_memoire=100):
    """EAT = h x (t_TLB + t_mém) + (1 - h) x (t_TLB + 2 x t_mém)
    - TLB hit  : 1 accès mémoire (la donnée)
    - TLB miss : 2 accès mémoire (la table des pages, puis la donnée)"""
    if taux_succes < 0 or taux_succes > 1:
        raise ValueError("Le taux de succès doit être entre 0 et 1.")
    succes = taux_succes * (temps_tlb + temps_memoire)
    echec = (1 - taux_succes) * (temps_tlb + 2 * temps_memoire)
    return succes + echec


def eat_avec_defauts(taux_succes, taux_defaut, temps_tlb=20, temps_memoire=100,
                     temps_defaut=8_000_000):
    """EAT' = (1 - p) x EAT + p x temps_defaut      (temps_defaut ≈ 8 ms = 8 000 000 ns)"""
    if taux_defaut < 0 or taux_defaut > 1:
        raise ValueError("Le taux de défauts doit être entre 0 et 1.")
    return (1 - taux_defaut) * eat(taux_succes, temps_tlb, temps_memoire) + taux_defaut * temps_defaut

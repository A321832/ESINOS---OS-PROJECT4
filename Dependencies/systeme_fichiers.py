"""
systeme_fichiers.py — Mini système de fichiers à inodes (bonus)

Le "disque" est un fichier ordinaire (disk.img) découpé en BLOCS de 512 octets.
On ne lit et n'écrit jamais le disque autrement que bloc par bloc, comme un
vrai pilote de disque (fonctions lire_bloc et ecrire_bloc).

Plan du disque (256 blocs x 512 octets = 128 Kio) :

    bloc 0       superbloc : la signature "ESF2" (pour reconnaître le disque)
    bloc 1       bitmaps   : 256 octets pour les blocs + 64 octets pour les inodes
                             (1 = occupé, 0 = libre)
    blocs 2 à 9  table des inodes : 64 inodes de 64 octets (8 par bloc)
    blocs 10+    blocs de données (les contenus des fichiers et des répertoires)

Un INODE décrit un fichier ou un répertoire. Il fait 64 octets = 16 entiers :
    [utilise, type, taille, direct_0, ..., direct_11, indirect]
    - 12 pointeurs DIRECTS : numéros des 12 premiers blocs du contenu
    - 1 pointeur INDIRECT  : numéro d'un bloc qui contient 128 autres numéros
    -> un fichier peut avoir au plus 12 + 128 = 140 blocs (71 680 octets)
    Le numéro de bloc 0 veut dire "pas de bloc" (le bloc 0 est le superbloc).

Un RÉPERTOIRE est un inode dont le contenu est une liste d'entrées de 32 octets :
    nom (28 octets) + numéro d'inode (4 octets)
    Chaque répertoire contient "." (lui-même) et ".." (son parent).
    L'inode 0 est la racine "/".

Chemins : absolus ("/docs/cours.txt") ou relatifs au répertoire courant
("cours.txt", "../todo.txt").
"""

import os
import struct

# ---- Géométrie du disque ---------------------------------------------------
TAILLE_BLOC = 512
NB_BLOCS = 256
NB_INODES = 64
TAILLE_INODE = 64
INODES_PAR_BLOC = TAILLE_BLOC // TAILLE_INODE          # 8
PREMIER_BLOC_INODES = 2
PREMIER_BLOC_DONNEES = PREMIER_BLOC_INODES + NB_INODES // INODES_PAR_BLOC   # 10

NB_DIRECTS = 12
POINTEURS_PAR_BLOC = TAILLE_BLOC // 4                 # 128 numéros de 4 octets
TAILLE_ENTREE = 32                                    # entrée de répertoire
TAILLE_NOM = 28

SIGNATURE = b"ESF2"
FICHIER = 1
REPERTOIRE = 2
RACINE = 0                    # numéro d'inode du répertoire racine "/"


class ErreurFS(Exception):
    """Erreur du système de fichiers (fichier introuvable, disque plein...)."""


def formater(chemin_disque):
    """Crée un disque vide et renvoie le système de fichiers prêt à l'emploi."""
    # 1. Un fichier rempli de zéros
    with open(chemin_disque, "wb") as f:
        f.write(bytes(NB_BLOCS * TAILLE_BLOC))
    # 2. Le superbloc
    with open(chemin_disque, "r+b") as f:
        f.write(SIGNATURE)
    fs = SystemeFichiers(chemin_disque)
    # 3. Les blocs système (superbloc, bitmaps, inodes) sont marqués occupés
    blocs, inodes = fs.lire_bitmaps()
    for b in range(PREMIER_BLOC_DONNEES):
        blocs[b] = 1
    # 4. La racine : inode 0, type répertoire, avec "." et ".."
    inodes[RACINE] = 1
    fs.ecrire_bitmaps(blocs, inodes)
    fs.ecrire_inode(fs.inode_vide(RACINE, REPERTOIRE))
    fs.ecrire_repertoire(RACINE, [[".", RACINE], ["..", RACINE]])
    return fs


class SystemeFichiers:

    def __init__(self, chemin_disque):
        if not os.path.exists(chemin_disque):
            raise ErreurFS("Disque '" + chemin_disque + "' introuvable : formatez-le d'abord.")
        self.disque = chemin_disque
        if self.lire_bloc(0)[:4] != SIGNATURE:
            raise ErreurFS("Ce fichier n'est pas un disque esinos (signature invalide).")
        self.courant = RACINE      # répertoire courant (comme dans un terminal)

    # =========================================================================
    #  Niveau 1 : lire / écrire un bloc
    # =========================================================================
    def lire_bloc(self, numero):
        with open(self.disque, "rb") as f:
            f.seek(numero * TAILLE_BLOC)       # se placer au début du bloc
            return f.read(TAILLE_BLOC)

    def ecrire_bloc(self, numero, donnees):
        donnees = donnees[:TAILLE_BLOC]
        donnees = donnees + bytes(TAILLE_BLOC - len(donnees))   # compléter avec des zéros
        with open(self.disque, "r+b") as f:
            f.seek(numero * TAILLE_BLOC)
            f.write(donnees)

    # =========================================================================
    #  Niveau 2 : bitmaps (qui est libre, qui est occupé ?)
    # =========================================================================
    def lire_bitmaps(self):
        """Renvoie deux listes de 0/1 : une pour les blocs, une pour les inodes."""
        octets = self.lire_bloc(1)
        blocs = list(octets[0:NB_BLOCS])
        inodes = list(octets[NB_BLOCS:NB_BLOCS + NB_INODES])
        return blocs, inodes

    def ecrire_bitmaps(self, blocs, inodes):
        self.ecrire_bloc(1, bytes(blocs) + bytes(inodes))

    def allouer_bloc(self):
        """Prend le PREMIER bloc de données libre (stratégie first-fit)."""
        blocs, inodes = self.lire_bitmaps()
        for b in range(PREMIER_BLOC_DONNEES, NB_BLOCS):
            if blocs[b] == 0:
                blocs[b] = 1
                self.ecrire_bitmaps(blocs, inodes)
                return b
        raise ErreurFS("Disque plein : plus aucun bloc de données libre.")

    def liberer_bloc(self, b):
        blocs, inodes = self.lire_bitmaps()
        blocs[b] = 0
        self.ecrire_bitmaps(blocs, inodes)

    def allouer_inode(self):
        blocs, inodes = self.lire_bitmaps()
        for i in range(NB_INODES):
            if inodes[i] == 0:
                inodes[i] = 1
                self.ecrire_bitmaps(blocs, inodes)
                return i
        raise ErreurFS("Table des inodes pleine.")

    def liberer_inode(self, i):
        blocs, inodes = self.lire_bitmaps()
        inodes[i] = 0
        self.ecrire_bitmaps(blocs, inodes)

    def blocs_libres(self):
        blocs, inodes = self.lire_bitmaps()
        return blocs[PREMIER_BLOC_DONNEES:].count(0)

    # =========================================================================
    #  Niveau 3 : inodes
    #  En mémoire, un inode est un dictionnaire :
    #  {"numero": 3, "type": FICHIER, "taille": 120, "directs": [12 numéros], "indirect": 0}
    # =========================================================================
    def inode_vide(self, numero, type_inode):
        return {"numero": numero, "type": type_inode, "taille": 0,
                "directs": [0] * NB_DIRECTS, "indirect": 0}

    def position_inode(self, numero):
        """Dans quel bloc, et à quel endroit du bloc, se trouve l'inode `numero` ?"""
        bloc = PREMIER_BLOC_INODES + numero // INODES_PAR_BLOC
        decalage = (numero % INODES_PAR_BLOC) * TAILLE_INODE
        return bloc, decalage

    def lire_inode(self, numero):
        bloc, decalage = self.position_inode(numero)
        octets = self.lire_bloc(bloc)[decalage:decalage + TAILLE_INODE]
        valeurs = struct.unpack("<16i", octets)        # 16 entiers de 4 octets
        return {"numero": numero, "type": valeurs[1], "taille": valeurs[2],
                "directs": list(valeurs[3:15]), "indirect": valeurs[15]}

    def ecrire_inode(self, inode):
        valeurs = [1, inode["type"], inode["taille"]] + inode["directs"] + [inode["indirect"]]
        octets_inode = struct.pack("<16i", *valeurs)
        bloc, decalage = self.position_inode(inode["numero"])
        contenu = bytearray(self.lire_bloc(bloc))     # on modifie seulement nos 64 octets
        contenu[decalage:decalage + TAILLE_INODE] = octets_inode
        self.ecrire_bloc(bloc, bytes(contenu))

    def effacer_inode(self, inode):
        """Libère tous les blocs de l'inode, puis l'inode lui-même."""
        for b in self.blocs_de(inode):
            self.liberer_bloc(b)
        if inode["indirect"] != 0:
            self.liberer_bloc(inode["indirect"])
        bloc, decalage = self.position_inode(inode["numero"])
        contenu = bytearray(self.lire_bloc(bloc))
        contenu[decalage:decalage + TAILLE_INODE] = bytes(TAILLE_INODE)
        self.ecrire_bloc(bloc, bytes(contenu))
        self.liberer_inode(inode["numero"])

    # =========================================================================
    #  Niveau 4 : contenu d'un inode (suite de blocs)
    # =========================================================================
    def blocs_de(self, inode):
        """Liste des blocs du contenu, dans l'ordre : directs puis indirects."""
        liste = []
        for b in inode["directs"]:
            if b != 0:
                liste.append(b)
        if inode["indirect"] != 0:
            pointeurs = struct.unpack("<128i", self.lire_bloc(inode["indirect"]))
            for b in pointeurs:
                if b != 0:
                    liste.append(b)
        return liste

    def lire_contenu(self, inode):
        donnees = b""
        for b in self.blocs_de(inode):
            donnees = donnees + self.lire_bloc(b)
        return donnees[:inode["taille"]]          # on enlève les zéros de la fin

    def ecrire_contenu(self, inode, donnees):
        """Remplace le contenu : on libère les anciens blocs puis on en alloue de nouveaux."""
        nb_blocs = (len(donnees) + TAILLE_BLOC - 1) // TAILLE_BLOC   # arrondi au-dessus
        if nb_blocs > NB_DIRECTS + POINTEURS_PAR_BLOC:
            raise ErreurFS("Fichier trop gros (140 blocs maximum).")

        # Vérifier qu'il y a assez de place AVANT de toucher à quoi que ce soit
        besoin = nb_blocs
        if nb_blocs > NB_DIRECTS:
            besoin = besoin + 1                   # + le bloc d'indirection
        disponibles = self.blocs_libres() + len(self.blocs_de(inode))
        if inode["indirect"] != 0:
            disponibles = disponibles + 1
        if besoin > disponibles:
            raise ErreurFS("Espace disque insuffisant.")

        # 1. Libérer l'ancien contenu
        for b in self.blocs_de(inode):
            self.liberer_bloc(b)
        if inode["indirect"] != 0:
            self.liberer_bloc(inode["indirect"])
            inode["indirect"] = 0

        # 2. Écrire les données, bloc par bloc
        nouveaux = []
        for i in range(nb_blocs):
            b = self.allouer_bloc()
            self.ecrire_bloc(b, donnees[i * TAILLE_BLOC:(i + 1) * TAILLE_BLOC])
            nouveaux.append(b)

        # 3. Les 12 premiers dans les pointeurs directs...
        directs = nouveaux[:NB_DIRECTS]
        inode["directs"] = directs + [0] * (NB_DIRECTS - len(directs))
        # ...les suivants dans le bloc d'indirection
        if nb_blocs > NB_DIRECTS:
            suite = nouveaux[NB_DIRECTS:]
            inode["indirect"] = self.allouer_bloc()
            pointeurs = suite + [0] * (POINTEURS_PAR_BLOC - len(suite))
            self.ecrire_bloc(inode["indirect"], struct.pack("<128i", *pointeurs))

        inode["taille"] = len(donnees)
        self.ecrire_inode(inode)

    # =========================================================================
    #  Niveau 5 : répertoires et chemins
    # =========================================================================
    def lire_repertoire(self, numero):
        """Liste des entrées [nom, numero_inode] d'un répertoire (avec "." et "..")."""
        contenu = self.lire_contenu(self.lire_inode(numero))
        entrees = []
        for i in range(0, len(contenu), TAILLE_ENTREE):
            nom = contenu[i:i + TAILLE_NOM].rstrip(b"\0").decode("utf-8")
            num = struct.unpack("<i", contenu[i + TAILLE_NOM:i + TAILLE_ENTREE])[0]
            entrees.append([nom, num])
        return entrees

    def ecrire_repertoire(self, numero, entrees):
        contenu = b""
        for nom, num in entrees:
            nom_octets = nom.encode("utf-8")
            contenu = contenu + nom_octets + bytes(TAILLE_NOM - len(nom_octets)) + struct.pack("<i", num)
        self.ecrire_contenu(self.lire_inode(numero), contenu)

    def entrees_visibles(self, numero):
        """Comme lire_repertoire, mais sans "." et ".."."""
        resultat = []
        for nom, num in self.lire_repertoire(numero):
            if nom != "." and nom != "..":
                resultat.append([nom, num])
        return resultat

    def chercher(self, repertoire, nom):
        """Numéro d'inode de `nom` dans `repertoire`, ou None s'il n'existe pas."""
        for n, num in self.lire_repertoire(repertoire):
            if n == nom:
                return num
        return None

    def parent_de(self, repertoire):
        return self.chercher(repertoire, "..")

    def trouver(self, chemin):
        """Chemin -> numéro d'inode. On part de la racine (chemin qui commence
        par "/") ou du répertoire courant, et on descend morceau par morceau."""
        if chemin == "":
            raise ErreurFS("Chemin vide.")
        if chemin.startswith("/"):
            numero = RACINE
        else:
            numero = self.courant
        for morceau in chemin.split("/"):
            if morceau == "":
                continue                         # "//" ou "/" final
            if self.lire_inode(numero)["type"] != REPERTOIRE:
                raise ErreurFS("'" + chemin + "' : un élément du chemin n'est pas un répertoire.")
            numero = self.chercher(numero, morceau)
            if numero is None:
                raise ErreurFS("'" + chemin + "' introuvable.")
        return numero

    def separer(self, chemin):
        """"/docs/cours.txt" -> (inode de /docs, "cours.txt")."""
        chemin = chemin.rstrip("/")
        if "/" in chemin:
            position = chemin.rfind("/")
            chemin_parent = chemin[:position]
            nom = chemin[position + 1:]
            if chemin_parent == "":
                chemin_parent = "/"
            parent = self.trouver(chemin_parent)
        else:
            parent = self.courant
            nom = chemin
        if self.lire_inode(parent)["type"] != REPERTOIRE:
            raise ErreurFS("'" + chemin + "' : le parent n'est pas un répertoire.")
        if nom == "" or nom == "." or nom == ".." or len(nom.encode("utf-8")) > TAILLE_NOM:
            raise ErreurFS("Nom invalide (1 à 28 octets, sans '/', ni '.' ni '..').")
        return parent, nom

    def nouvel_element(self, parent, nom, type_inode):
        """Alloue un inode et ajoute l'entrée [nom, inode] dans le répertoire parent."""
        if self.chercher(parent, nom) is not None:
            raise ErreurFS("'" + nom + "' existe déjà.")
        numero = self.allouer_inode()
        inode = self.inode_vide(numero, type_inode)
        self.ecrire_inode(inode)
        try:
            self.ecrire_repertoire(parent, self.lire_repertoire(parent) + [[nom, numero]])
        except ErreurFS:
            self.effacer_inode(inode)          # on annule si le disque est plein
            raise
        return inode

    def retirer_entree(self, parent, numero):
        """Enlève du répertoire parent l'entrée qui pointe sur l'inode `numero`."""
        entrees = []
        for nom, num in self.lire_repertoire(parent):
            if num != numero:
                entrees.append([nom, num])
        self.ecrire_repertoire(parent, entrees)

    # =========================================================================
    #  Commandes : fichiers
    # =========================================================================
    def creer(self, chemin, donnees=b""):
        parent, nom = self.separer(chemin)
        inode = self.nouvel_element(parent, nom, FICHIER)
        if len(donnees) > 0:
            try:
                self.ecrire_contenu(inode, donnees)
            except ErreurFS:
                self.retirer_entree(parent, inode["numero"])   # on annule la création
                self.effacer_inode(inode)
                raise
        return inode["numero"]

    def inode_fichier(self, chemin):
        inode = self.lire_inode(self.trouver(chemin))
        if inode["type"] == REPERTOIRE:
            raise ErreurFS("'" + chemin + "' est un répertoire.")
        return inode

    def lire(self, chemin):
        return self.lire_contenu(self.inode_fichier(chemin))

    def ecrire(self, chemin, donnees, ajouter=False):
        inode = self.inode_fichier(chemin)
        if ajouter:
            donnees = self.lire_contenu(inode) + donnees
        self.ecrire_contenu(inode, donnees)

    def supprimer(self, chemin):
        """rm : libère les blocs et l'inode, puis retire le nom du répertoire."""
        parent, nom = self.separer(chemin)
        inode = self.inode_fichier(chemin)
        self.effacer_inode(inode)
        self.retirer_entree(parent, inode["numero"])

    # =========================================================================
    #  Commandes : répertoires
    # =========================================================================
    def mkdir(self, chemin):
        parent, nom = self.separer(chemin)
        inode = self.nouvel_element(parent, nom, REPERTOIRE)
        try:
            self.ecrire_repertoire(inode["numero"], [[".", inode["numero"]], ["..", parent]])
        except ErreurFS:
            self.retirer_entree(parent, inode["numero"])
            self.effacer_inode(self.lire_inode(inode["numero"]))
            raise
        return inode["numero"]

    def rmdir(self, chemin):
        """Supprime un répertoire VIDE."""
        numero = self.trouver(chemin)
        if numero == RACINE:
            raise ErreurFS("Impossible de supprimer la racine.")
        inode = self.lire_inode(numero)
        if inode["type"] != REPERTOIRE:
            raise ErreurFS("'" + chemin + "' n'est pas un répertoire (utilisez rm).")
        if len(self.entrees_visibles(numero)) > 0:
            raise ErreurFS("'" + chemin + "' n'est pas vide.")
        # Interdit de supprimer le répertoire courant ou un de ses parents
        r = self.courant
        while True:
            if r == numero:
                raise ErreurFS("Impossible de supprimer le répertoire courant ou un de ses parents.")
            if r == RACINE:
                break
            r = self.parent_de(r)
        parent = self.parent_de(numero)
        self.effacer_inode(inode)
        self.retirer_entree(parent, numero)

    def cd(self, chemin):
        numero = self.trouver(chemin)
        if self.lire_inode(numero)["type"] != REPERTOIRE:
            raise ErreurFS("'" + chemin + "' n'est pas un répertoire.")
        self.courant = numero

    def pwd(self, numero=None):
        """Chemin complet d'un répertoire : on remonte les ".." jusqu'à la racine
        et on cherche à chaque fois notre nom dans le parent."""
        if numero is None:
            numero = self.courant
        morceaux = []
        while numero != RACINE:
            parent = self.parent_de(numero)
            for nom, num in self.entrees_visibles(parent):
                if num == numero:
                    morceaux.insert(0, nom)
            numero = parent
        return "/" + "/".join(morceaux)

    def ls(self, chemin="."):
        """Liste [nom, inode, taille] ; les noms de répertoires finissent par "/"."""
        numero = self.trouver(chemin)
        if self.lire_inode(numero)["type"] != REPERTOIRE:
            raise ErreurFS("'" + chemin + "' n'est pas un répertoire.")
        resultat = []
        for nom, num in self.entrees_visibles(numero):
            inode = self.lire_inode(num)
            if inode["type"] == REPERTOIRE:
                nom = nom + "/"
            resultat.append([nom, num, inode["taille"]])
        return resultat

    def stat(self, chemin):
        return self.lire_inode(self.trouver(chemin))

    # =========================================================================
    #  Affichages
    # =========================================================================
    def arbre(self, chemin="/"):
        """Arborescence, comme la commande tree."""
        numero = self.trouver(chemin)
        lignes = [self.pwd(numero)]
        self.ajouter_branches(numero, "", lignes)
        return "\n".join(lignes)

    def ajouter_branches(self, repertoire, prefixe, lignes):
        """Fonction récursive : affiche le contenu de `repertoire` puis
        s'appelle elle-même pour chaque sous-répertoire."""
        entrees = self.entrees_visibles(repertoire)
        for i in range(len(entrees)):
            nom, num = entrees[i]
            dernier = (i == len(entrees) - 1)
            branche = "└── " if dernier else "├── "
            inode = self.lire_inode(num)
            if inode["type"] == REPERTOIRE:
                lignes.append(prefixe + branche + nom + "/  [inode " + str(num) + "]")
                suite = "    " if dernier else "│   "
                self.ajouter_branches(num, prefixe + suite, lignes)
            else:
                lignes.append(prefixe + branche + nom + "  (" + str(inode["taille"]) +
                              " o)  [inode " + str(num) + "]")

    def chemins_complets(self, repertoire, chemin, resultat):
        """Remplit `resultat` : numéro d'inode -> chemin complet (récursif)."""
        for nom, num in self.entrees_visibles(repertoire):
            resultat[num] = chemin + nom
            if self.lire_inode(num)["type"] == REPERTOIRE:
                resultat[num] = resultat[num] + "/"
                self.chemins_complets(num, resultat[num], resultat)

    def table_inodes(self):
        chemins = {RACINE: "/"}
        self.chemins_complets(RACINE, "/", chemins)
        entete = f"{'Inode':>5}  {'Type':<5}{'Taille':>8}  {'Chemin':<22}{'Indir.':>7}  Blocs directs"
        lignes = [entete, "-" * (len(entete) + 20)]
        blocs, inodes = self.lire_bitmaps()
        for i in range(NB_INODES):
            if inodes[i] == 1:
                inode = self.lire_inode(i)
                type_txt = "dir" if inode["type"] == REPERTOIRE else "file"
                directs = []
                for b in inode["directs"]:
                    if b != 0:
                        directs.append(b)
                indirect = "-" if inode["indirect"] == 0 else str(inode["indirect"])
                lignes.append(f"{i:>5}  {type_txt:<5}{inode['taille']:>8}  {chemins.get(i, '?'):<22}"
                              f"{indirect:>7}  {directs}")
        return "\n".join(lignes)

    def carte_blocs(self):
        """S=superbloc B=bitmaps I=inodes #=occupé .=libre (64 blocs par ligne)."""
        blocs, inodes = self.lire_bitmaps()
        symboles = ""
        for b in range(NB_BLOCS):
            if b == 0:
                symboles = symboles + "S"
            elif b == 1:
                symboles = symboles + "B"
            elif b < PREMIER_BLOC_DONNEES:
                symboles = symboles + "I"
            elif blocs[b] == 1:
                symboles = symboles + "#"
            else:
                symboles = symboles + "."
        lignes = []
        for debut in range(0, NB_BLOCS, 64):
            lignes.append(symboles[debut:debut + 64])
        libres = self.blocs_libres()
        occupes = NB_BLOCS - PREMIER_BLOC_DONNEES - libres
        lignes.append(f"S=superbloc B=bitmaps I=inodes #=occupé .=libre  |  données : "
                      f"{occupes} occupés / {libres} libres (blocs de {TAILLE_BLOC} o)")
        return "\n".join(lignes)

    def infos(self):
        return (f"Disque '{self.disque}' : {NB_BLOCS} blocs x {TAILLE_BLOC} o = "
                f"{NB_BLOCS * TAILLE_BLOC // 1024} Kio | {NB_INODES} inodes | "
                f"données à partir du bloc {PREMIER_BLOC_DONNEES}")

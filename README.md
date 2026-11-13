# esinos — Noyau de système d'exploitation simulé (version simple)

Simulation d'un système d'exploitation en Python :
**ordonnanceur de processus**, **gestionnaire mémoire** (pagination, TLB, remplacement de pages)
et, en bonus, un **mini système de fichiers à inodes** avec répertoires, stocké dans un fichier-disque.

Le code est écrit pour être compris par des débutants : seulement des fonctions, des boucles,
des listes et des dictionnaires, des noms en français et des commentaires partout.

## Installation

- Python 3.8 ou plus (sur Windows, cocher « Add python.exe to PATH » à l'installation).
- Le menu, les démos et les tests n'ont besoin de **rien d'autre**.
- Pour les images et le rapport PDF : `python -m pip install matplotlib reportlab`

## Lancement

Ouvrir un terminal dans le dossier du projet (celui qui contient `main.py`) :

```bash
python main.py                  # menu interactif
python main.py demo sched       # démo 1 : Gantt FCFS / SJF / RR
python main.py demo mem         # démo 2 : éviction FIFO pas à pas, puis comparaison LRU
python main.py demo fs          # démo 3 : fichiers, répertoires, table des inodes
python main.py demo all         # les trois démos (ajouter --no-pause pour tout dérouler d'un coup)
python main.py report           # résultats texte + images dans results/
python tests/test_esinos.py     # 16 tests
python Tools/rapport.py         # régénère report.pdf (mettre votre nom dans le fichier avant)
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | Menu, saisie, démos de soutenance. Aucun calcul : il appelle les modules ci-dessous. |
| `Dependencies/ordonnanceur.py` | FCFS, SJF, Round Robin, Priority ; Gantt en texte ; temps de fin, séjour, attente, réponse.
| `Dependencies/memoire.py` | FIFO, LRU, Optimal pas à pas ; tableau du cours ; anomalie de Belady ; traduction adresse logique → physique avec table des pages et TLB ; EAT |
| `Dependencies/systeme_fichiers.py` | Disque `disk.img` de 256 blocs × 512 o : superbloc, bitmaps, 64 inodes (12 pointeurs directs + 1 indirect), répertoires avec `.` et `..`, chemins absolus et relatifs ; créer, lire, écrire, supprimer, `mkdir`, `rmdir`, `cd`, `pwd`, `tree`, `ls`, `stat` |
| `Tools/graphiques.py` | Images PNG (Gantt, Belady, EAT). Seul fichier qui utilise matplotlib. |
| `tests/test_esinos.py` | 16 tests sur les exemples du cours |
| `Tools/rapport.py` | Génère `report.pdf` à partir des vrais résultats du programme |

## Conventions

- **Priorité** : la plus petite valeur est la plus prioritaire.
- **Égalités** : départagées par l'arrivée, puis l'ordre de saisie.
- **Round Robin** : un processus qui arrive pendant un quantum entre dans la file *avant* le processus interrompu.
- **Optimal** : si plusieurs pages ne servent plus jamais, on chasse la plus anciennement chargée.
- **EAT** : `h·(t_TLB + t_mém) + (1−h)·(t_TLB + 2·t_mém)` ; avec défauts : `(1−p)·EAT + p·t_défaut`.

## Résultats principaux (jeu par défaut)

| Algorithme | Attente moy. | Séjour moy. |
|---|---|---|
| FCFS | 11.00 | 16.60 |
| SJF | 7.80 | 13.40 |
| Round Robin (q=3) | 14.20 | 19.80 |
| Priority | 10.20 | 15.80 |

Chaîne `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1`, 3 cadres : **FIFO 15, LRU 12, OPT 9 défauts**.
Chaîne `1 2 3 4 1 2 5 1 2 3 4 5` avec FIFO : 9 défauts avec 3 cadres, **10 avec 4** (anomalie de Belady).

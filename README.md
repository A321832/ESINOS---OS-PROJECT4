# esinos — Noyau de système d'exploitation simulé (version simple)

Simulation d'un système d'exploitation en Python :
**ordonnanceur de processus** et **gestionnaire mémoire** (pagination, TLB, remplacement de pages).

Le code est écrit pour être compris par des débutants : seulement des fonctions, des boucles,
des listes et des dictionnaires, des noms en français et des commentaires partout.

## Installation

- Python 3.8 ou plus (sur Windows, cocher « Add python.exe to PATH » à l'installation).
- Le menu et les tests n'ont besoin de **rien d'autre**.
- Pour les images et le rapport PDF : `python -m pip install matplotlib reportlab`

## Lancement

Ouvrir un terminal dans le dossier du projet (celui qui contient `main.py`) :

```bash
python main.py                  # menu interactif
python main.py report           # résultats texte + images dans results/
python tests/test_esinos.py     # 11 tests
python Tools/rapport.py         # régénère report.pdf (mettre votre nom dans le fichier avant)
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | Menu, saisie et génération des résultats. Aucun calcul : il appelle les modules ci-dessous. |
| `Dependencies/ordonnanceur.py` | FCFS, SJF, Round Robin, Priority ; Gantt en texte ; temps de fin, séjour, attente, réponse. |
| `Dependencies/memoire.py` | FIFO, LRU, Optimal pas à pas ; tableau du cours ; anomalie de Belady ; traduction adresse logique → physique avec table des pages et TLB ; EAT |
| `Tools/graphiques.py` | Images PNG (Gantt, Belady, EAT). Seul fichier qui utilise matplotlib. |
| `tests/test_esinos.py` | 11 tests sur les exemples du cours |
| `Tools/rapport.py` | Génère `report.pdf` à partir des vrais résultats du programme |

## Conventions

- **Priorité** : la plus petite valeur est la plus prioritaire.
- **Égalités** : départagées par l'arrivée, puis l'ordre de saisie.
- **Round Robin** : un processus qui arrive pendant un quantum entre dans la file *avant* le processus interrompu.
- **Optimal** : si plusieurs pages ne servent plus jamais, on chasse la plus anciennement chargée.
- **EAT** : `h·(t_TLB + t_mém) + (1−h)·(t_TLB + 2·t_mém)` ; avec défauts : `(1−p)·EAT + p·t_défaut`.

## Résultats principaux (jeu par défaut)

Jeu par défaut : P1 (durée 8, priorité 3), P2 (4, 1), P3 (9, 4), P4 (5, 2), P5 (2, 5), **tous arrivés à t = 0**.

| Algorithme | Attente moy. | Séjour moy. | Réponse moy. |
|---|---|---|---|
| FCFS | 13.40 | 19.00 | 13.40 |
| SJF | 7.60 | 13.20 | 7.60 |
| Round Robin (q=3) | 16.00 | 21.60 | 6.00 |
| Priority | 11.20 | 16.80 | 11.20 |

Chaîne `7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1`, 3 cadres : **FIFO 15, LRU 12, OPT 9 défauts**.
Chaîne `1 2 3 4 1 2 5 1 2 3 4 5` avec FIFO : 9 défauts avec 3 cadres, **10 avec 4** (anomalie de Belady).

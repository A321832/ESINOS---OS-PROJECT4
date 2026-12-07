test bendada

## Contributors

<a href="https://github.com/aymanespooky">
  <img src="https://github.com/aymanespooky.png" width="80px;" alt="aymanespooky"/>
  </a>
SOURRAKH Aymane

------------------------------------------------------------------------------

<a href="https://github.com/A321832">
  <img src="https://github.com/A321832.png" width="80px;" alt="A321832"/>
  </a>
  AROUSSI Ahmed

  ------------------------------------------------------------------------------

<a href="https://github.com/bendaniayman-spec">
  <img src="https://github.com/bendaniayman-spec.png" width="80px;" alt="bendaniayman-spec"/>
  </a>
  BENDANI Aymane

  ------------------------------------------------------------------------------

<a href="https://github.com/taher12334">
  <img src="https://github.com/taher12334.png" width="80px;" alt="taher12334"/>
  </a>
LYAZGHI Taher


# esinos — Noyau de système d'exploitation simulé (version simple)

Simulation d'un système d'exploitation en Python :
**ordonnanceur de processus** et **gestionnaire mémoire** (pagination, TLB, remplacement de pages).

## Installation

- Python 3.8 ou plus (sur Windows, cocher « Add python.exe to PATH » à l'installation).
- Le menu n'a besoin de **rien d'autre**.
- Pour les images PNG : `python -m pip install matplotlib`

## Lancement

Ouvrir un terminal dans le dossier du projet, puis :

```bash
cd code
python main.py                  # menu interactif
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `code/main.py` | Menu et saisie. Aucun calcul : il appelle les modules ci-dessous. |
| `code/Dependencies/ordonnanceur.py` | FCFS, SJF, Round Robin, Priority ; Gantt en texte ; temps de fin, séjour, attente, réponse. |
| `code/Dependencies/memoire.py` | FIFO, LRU, Optimal pas à pas ; traduction adresse logique → physique avec table des pages et TLB ; EAT |
| `code/Tools/graphiques.py` | Images PNG (Gantt). Seul fichier qui utilise matplotlib. |
| `report.pdf` | Rapport final du projet (4 pages) |
| `demo.mp4` | Vidéo de démonstration |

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

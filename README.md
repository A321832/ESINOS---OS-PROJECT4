<div align="center">

<img src="docs/logo.svg" width="110" alt="esinos">

# esinos

**Un mini noyau de système d'exploitation, simulé en Python.**<br>
Ordonnancement des processus · Mémoire virtuelle paginée · TLB

![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776ab?style=flat-square&logo=python&logoColor=white) ![4 modules](https://img.shields.io/badge/modules-4-0e8a16?style=flat-square) ![7 algorithmes](https://img.shields.io/badge/algorithmes-7-5319e7?style=flat-square) ![aucune dépendance](https://img.shields.io/badge/d%C3%A9pendances-aucune-e36209?style=flat-square)

<sub>Projet 4 — Systèmes d'Exploitation — UIR / ESIN — Équipe <b>T-riple A</b></sub>

</div>

<br>

<table>
<tr>
<td width="50%" valign="top">

### 01 · Ordonnanceur
Quatre politiques sur le même jeu de processus,<br>avec diagramme de Gantt et temps moyens.

`FCFS` `SJF` `Round Robin` `Priority`

</td>
<td width="50%" valign="top">

### 02 · Gestionnaire mémoire
Remplacement de pages pas à pas et traduction<br>d'adresses logiques avec TLB.

`FIFO` `LRU` `OPT` `TLB` `EAT`

</td>
</tr>
</table>

<br>

## Démarrage

```console
$ git clone https://github.com/A321832/ESINOS---OS-PROJECT4
$ cd ESINOS---OS-PROJECT4/code
$ python main.py
```

> [!TIP]
> Le menu fonctionne sans aucune bibliothèque externe. `matplotlib` sert seulement à exporter le Gantt en PNG.

<br>

## Architecture

```mermaid
flowchart LR
    U([Utilisateur]) --> M[main.py<br/>menus et saisie]
    M --> O[ordonnanceur.py<br/>FCFS · SJF · RR · Priority]
    M --> R[memoire.py<br/>FIFO · LRU · OPT<br/>TLB · EAT]
    O --> G[graphiques.py<br/>Gantt PNG]
```

<br>

## Ce que fait chaque module

<details open>
<summary><b>Ordonnanceur</b> — <code>code/Dependencies/ordonnanceur.py</code></summary>
<br>

| Politique | Préemptive | Critère de choix |
|:--|:--:|:--|
| FCFS | ✗ | ordre d'arrivée |
| SJF | ✗ | durée la plus courte |
| Priority | ✗ | plus petite valeur |
| Round Robin | ✓ | quantum ; le nouvel arrivant passe avant le processus interrompu |

<sub>Égalités départagées par l'arrivée, puis l'ordre de saisie.</sub>

</details>

<details>
<summary><b>Gestionnaire mémoire</b> — <code>code/Dependencies/memoire.py</code></summary>
<br>

| Algorithme | Page chassée |
|:--|:--|
| FIFO | la plus anciennement chargée |
| LRU | la moins récemment utilisée |
| OPT | celle utilisée le plus tard dans le futur |

<sub>OPT : si plusieurs pages ne servent plus, on chasse la plus anciennement chargée.</sub>

</details>

<details>
<summary><b>Formules</b> — temps d'accès effectif</summary>
<br>

$$EAT = h\,(t_{TLB} + t_{m}) + (1-h)\,(t_{TLB} + 2\,t_{m})$$

$$EAT' = (1-p)\,EAT + p\;t_{défaut}$$

</details>

<br>

## Résultats sur le jeu par défaut

<sub>Processus P1 (8, prio 3) · P2 (4, 1) · P3 (9, 4) · P4 (5, 2) · P5 (2, 5), tous arrivés à t = 0 — chaîne <code>7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1</code></sub>

<table>
<tr><th>Ordonnancement</th><th>Remplacement (3 cadres)</th></tr>
<tr><td valign="top">

| | Attente | Séjour | Réponse |
|:--|--:|--:|--:|
| FCFS | 13.40 | 19.00 | 13.40 |
| SJF | **7.60** | **13.20** | 7.60 |
| RR q=3 | 16.00 | 21.60 | **6.00** |
| Priority | 11.20 | 16.80 | 11.20 |

</td><td valign="top">

| | Défauts |
|:--|--:|
| FIFO | 15 |
| LRU | 12 |
| OPT | **9** |

</td></tr>
</table>

<br>

## Livrables

| Livrable | Fichier |
|:--|:--|
| 📄 Rapport | [`report.pdf`](report.pdf) |
| 🎬 Démo | [`demo.mp4`](demo.mp4) |

<br>

<div align="center">

### Équipe T-riple A

<a href="https://github.com/A321832"><img src="https://github.com/A321832.png?size=128" width="64" alt="A321832"></a>&nbsp;&nbsp;
<a href="https://github.com/bendaniayman-spec"><img src="https://github.com/bendaniayman-spec.png?size=128" width="64" alt="bendaniayman-spec"></a>&nbsp;&nbsp;
<a href="https://github.com/aymanespooky"><img src="https://github.com/aymanespooky.png?size=128" width="64" alt="aymanespooky"></a>&nbsp;&nbsp;
<a href="https://github.com/taher12334"><img src="https://github.com/taher12334.png?size=128" width="64" alt="taher12334"></a>

<sub>AROUSSI Ahmed · BENDANI Aymane · SOURRAKH Aymane · LYAZGHI Taher</sub>

</div>

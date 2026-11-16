"""
test_esinos.py — Vérifie que le programme donne les résultats du cours.

Lancement :  python tests/test_esinos.py
Chaque fonction test_... vérifie un exemple classique (Silberschatz) :
si un résultat est faux, le test l'indique.
"""

import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "Dependencies"))

import ordonnanceur as o
import memoire as m


def P(nom, arrivee, duree, priorite=0):
    return o.nouveau_processus(nom, arrivee, duree, priorite)


def attente_moyenne(processus, gantt):
    return o.moyenne(o.calculer_temps(processus, gantt), "attente")


class TestOrdonnanceur(unittest.TestCase):

    def test_fcfs_effet_convoi(self):
        # 24, 3, 3 arrivés à 0 -> attentes 0, 24, 27 -> moyenne 17
        ps = [P("P1", 0, 24), P("P2", 0, 3), P("P3", 0, 3)]
        self.assertAlmostEqual(attente_moyenne(ps, o.fcfs(ps)), 17)

    def test_sjf(self):
        ps = [P("P1", 0, 6), P("P2", 0, 8), P("P3", 0, 7), P("P4", 0, 3)]
        gantt = o.sjf(ps)
        self.assertEqual([s[0] for s in gantt], ["P4", "P1", "P3", "P2"])
        self.assertAlmostEqual(attente_moyenne(ps, gantt), 7)

    def test_round_robin(self):
        ps = [P("P1", 0, 24), P("P2", 0, 3), P("P3", 0, 3)]
        self.assertAlmostEqual(attente_moyenne(ps, o.round_robin(ps, 4)), 17 / 3)

    def test_priorite(self):
        ps = [P("P1", 0, 10, 3), P("P2", 0, 1, 1), P("P3", 0, 2, 4), P("P4", 0, 1, 5), P("P5", 0, 5, 2)]
        self.assertAlmostEqual(attente_moyenne(ps, o.priorite(ps)), 8.2)

    def test_cpu_inactif(self):
        ps = [P("P1", 0, 2), P("P2", 5, 1)]
        gantt = o.fcfs(ps)
        self.assertEqual(gantt, [["P1", 0, 2], ["--", 2, 5], ["P2", 5, 6]])

    def test_regles_communes(self):
        # Pour tous les algorithmes : le CPU travaille exactement la somme des
        # durées, et aucun temps d'attente n'est négatif.
        ps = o.PROCESSUS_PAR_DEFAUT
        somme = sum(p["duree"] for p in ps)
        for nom, gantt in o.tous_les_algorithmes(ps, 3):
            travail = sum(fin - debut for n, debut, fin in gantt if n != o.INACTIF)
            self.assertEqual(travail, somme, nom)
            for r in o.calculer_temps(ps, gantt):
                self.assertGreaterEqual(r["attente"], 0, nom)


class TestMemoire(unittest.TestCase):

    def test_chaine_du_cours(self):
        refs = m.REFERENCES_PAR_DEFAUT
        self.assertEqual(m.nombre_defauts(m.simuler(refs, 3, "FIFO")), 15)
        self.assertEqual(m.nombre_defauts(m.simuler(refs, 3, "LRU")), 12)
        self.assertEqual(m.nombre_defauts(m.simuler(refs, 3, "OPT")), 9)

    def test_anomalie_de_belady(self):
        refs = m.REFERENCES_BELADY
        self.assertEqual(m.nombre_defauts(m.simuler(refs, 3, "FIFO")), 9)
        self.assertEqual(m.nombre_defauts(m.simuler(refs, 4, "FIFO")), 10)

    def test_optimal_est_le_meilleur(self):
        refs = m.REFERENCES_PAR_DEFAUT
        for n in range(1, 6):
            opt = m.nombre_defauts(m.simuler(refs, n, "OPT"))
            self.assertLessEqual(opt, m.nombre_defauts(m.simuler(refs, n, "LRU")))
            self.assertLessEqual(opt, m.nombre_defauts(m.simuler(refs, n, "FIFO")))

    def test_traduction(self):
        t = m.traduire_adresses([612, 600])
        self.assertEqual((t[0]["page"], t[0]["offset"]), (2, 100))   # 612 = 2 x 256 + 100
        self.assertTrue(t[0]["defaut"])
        self.assertEqual(t[0]["physique"], t[0]["cadre"] * 256 + 100)
        self.assertTrue(t[1]["tlb"])                                # même page -> TLB hit
        self.assertFalse(t[1]["defaut"])

    def test_eat(self):
        self.assertAlmostEqual(m.eat(0.8), 140)
        self.assertAlmostEqual(m.eat(0.98), 122)


if __name__ == "__main__":
    unittest.main(verbosity=2)

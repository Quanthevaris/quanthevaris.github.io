"""Tests sans fenetre : python -m unittest -v"""

import unittest

from balistique import Balle, impact_prevu
from config import CHARGEUR, HAUTEUR, LARGEUR, VITESSE_BALLE
from missions import DIFFICULTES, MISSIONS, medaille, points


class TestConfig(unittest.TestCase):
    def test_fenetre(self):
        self.assertEqual((LARGEUR, HAUTEUR), (1280, 720))
        self.assertEqual(CHARGEUR, 5)


class TestMissions(unittest.TestCase):
    def test_cinq_missions(self):
        self.assertEqual(len(MISSIONS), 5)
        self.assertEqual(MISSIONS[0]["nom"], "Premiers tirs")

    def test_points(self):
        self.assertGreater(points("centre", 300), points("bord", 300))
        self.assertEqual(points("centre", 200), 200)

    def test_medailles(self):
        mission = MISSIONS[0]
        self.assertEqual(medaille(0, mission), 0)
        self.assertEqual(medaille(mission["medailles"][-1], mission), 3)

    def test_difficultes(self):
        self.assertEqual(sorted(DIFFICULTES), ["difficile", "facile", "normal"])
        self.assertTrue(DIFFICULTES["facile"]["aide"])


class TestBalistique(unittest.TestCase):
    def test_chute(self):
        point = impact_prevu((100, 100), 300, 0.0)
        self.assertGreater(point[1], 100)          # la balle tombe

    def test_vent(self):
        sans_vent = impact_prevu((100, 100), 300, 0.0)
        avec_vent = impact_prevu((100, 100), 300, 4.0)
        self.assertGreater(avec_vent[0], sans_vent[0])  # le vent pousse a droite

    def test_distance_parcourue(self):
        balle = Balle(0, 0, 0.0)
        distance = balle.avancer(0.5)
        self.assertAlmostEqual(distance, VITESSE_BALLE * 0.5, places=4)


if __name__ == "__main__":
    unittest.main()

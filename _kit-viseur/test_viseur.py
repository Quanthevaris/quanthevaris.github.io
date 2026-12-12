"""Tests du jeu « Dans le viseur » : sans affichage réel, sans audio, sans réseau.

    python -m unittest -v

Le pilote automatique des 20 étapes du guide vit dans le dépôt du site
(_maintenance/guide-viseur/essayer.py) ; ces tests vérifient le code livré.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import balistique  # noqa: E402
import config  # noqa: E402
import main  # noqa: E402
import missions  # noqa: E402
import sauvegarde  # noqa: E402
from cibles import Cible  # noqa: E402


class PhysiqueTests(unittest.TestCase):
    def test_le_sol_remonte_vers_l_horizon(self):
        self.assertEqual(config.sol(0), config.SOL_DEPART)
        self.assertEqual(config.sol(400), config.HORIZON)
        self.assertGreater(config.sol(100), config.sol(300))

    def test_reglages_de_jeu(self):
        self.assertEqual(config.LARGEUR, 1280)
        self.assertEqual(config.HAUTEUR, 720)
        self.assertEqual(config.CHARGEUR, 5)
        self.assertEqual(config.TAILLE_CIBLE, 3000)


class BalistiqueTests(unittest.TestCase):
    def test_chute_libre_pendant_une_seconde(self):
        balle = balistique.Balle(100, 100, 0)
        balle.avancer(1.0)
        self.assertAlmostEqual(balle.z, config.VITESSE_BALLE)
        self.assertAlmostEqual(balle.y, 100 + config.GRAVITE / 2, places=4)
        self.assertAlmostEqual(balle.x, 100, places=4)

    def test_le_vent_decale_la_balle(self):
        sans_vent = balistique.Balle(0, 0, 0)
        avec_vent = balistique.Balle(0, 0, 4)
        sans_vent.avancer(1.0)
        avec_vent.avancer(1.0)
        self.assertGreater(avec_vent.x, sans_vent.x)
        self.assertAlmostEqual(avec_vent.x, 0.5 * 4 * config.POUSSEE_VENT, places=4)

    def test_impact_prevu_sait_corriger_la_chute(self):
        sans_vent = balistique.impact_prevu((100, 200), 400, 0)
        avec_vent = balistique.impact_prevu((100, 200), 400, 4)
        temps = 400 / config.VITESSE_BALLE
        self.assertAlmostEqual(sans_vent[1], 200 + config.GRAVITE * temps ** 2 / 2, places=4)
        self.assertGreater(avec_vent[0], sans_vent[0])
        self.assertEqual(sans_vent[1], avec_vent[1])


class CiblesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((config.LARGEUR, config.HAUTEUR))

    def test_zones_de_toucher(self):
        cible = Cible("fixe", 100, 640)
        self.assertEqual(cible.toucher(cible.x, cible.y), "centre")
        self.assertEqual(cible.toucher(cible.x + cible.rayon * 0.6, cible.y), "bord")
        self.assertIsNone(cible.toucher(cible.x + cible.rayon * 2, cible.y))

    def test_images_de_formes_differentes(self):
        fixe = Cible("fixe", 100, 300)
        mobile = Cible("mobile", 100, 300, 70)
        self.assertEqual(fixe.image.get_width(), fixe.image.get_height())
        self.assertEqual(mobile.image.get_width(), 2 * mobile.image.get_height())


class MissionsTests(unittest.TestCase):
    def test_cinq_missions_coherentes(self):
        self.assertEqual(len(missions.MISSIONS), 5)
        for mission in missions.MISSIONS:
            self.assertGreaterEqual(mission["temps"], 30)
            self.assertGreaterEqual(mission["objectif"], 1)
            self.assertLessEqual(mission["objectif"], len(mission["cibles"]))
            self.assertEqual(sorted(mission["medailles"]), mission["medailles"])
            self.assertLess(mission["vent"][0], mission["vent"][1] + 1)

    def _mission(self):
        return missions.MISSIONS[0]  # seuils : 700, 1100, 1500

    def test_points(self):
        self.assertEqual(missions.points("centre", 0), 100)
        self.assertEqual(missions.points("bord", 0), 50)
        self.assertEqual(missions.points("centre", 200), 200)
        self.assertGreater(missions.points("bord", 400), missions.points("bord", 0))

    def test_medailles(self):
        mission = self._mission()
        self.assertEqual(missions.medaille(699, mission), 0)
        self.assertEqual(missions.medaille(700, mission), 1)
        self.assertEqual(missions.medaille(1100, mission), 2)
        self.assertEqual(missions.medaille(1500, mission), 3)

    def test_trois_difficultes(self):
        self.assertEqual(list(missions.DIFFICULTES), ["facile", "normal", "difficile"])
        self.assertTrue(missions.DIFFICULTES["facile"]["aide"])
        self.assertFalse(missions.DIFFICULTES["difficile"]["aide"])
        self.assertLess(missions.DIFFICULTES["facile"]["vent"],
                        missions.DIFFICULTES["difficile"]["vent"])


class SauvegardeTests(unittest.TestCase):
    def test_defauts_sans_fichier(self):
        with tempfile.TemporaryDirectory() as dossier:
            donnees = sauvegarde.charger(Path(dossier) / "absent.json")
        self.assertEqual(donnees, sauvegarde.DEFAUTS)

    def test_fichier_abime(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "sauvegarde.json"
            chemin.write_text("{ce n'est pas du json", encoding="utf-8")
            donnees = sauvegarde.charger(chemin)
        self.assertEqual(donnees, sauvegarde.DEFAUTS)

    def test_ecriture_et_relecture(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "sauvegarde.json"
            donnees = sauvegarde.charger(chemin)
            donnees["records"]["0"] = 1500
            sauvegarde.enregistrer(donnees, chemin)
            self.assertEqual(sauvegarde.charger(chemin), donnees)

    def test_records_ne_baissent_jamais(self):
        donnees = sauvegarde.charger(Path(tempfile.gettempdir()) / "inutilise.json")
        self.assertTrue(sauvegarde.ajouter_record(donnees, 0, 1000))
        self.assertTrue(sauvegarde.ajouter_record(donnees, 0, 1500))
        self.assertFalse(sauvegarde.ajouter_record(donnees, 0, 1200))
        self.assertEqual(donnees["records"]["0"], 1500)


class JeuTests(unittest.TestCase):
    def test_menu_puis_mission(self):
        jeu = main.Jeu()
        self.assertEqual(jeu.etat, "menu")
        self.assertIsNone(jeu.partie)
        for _ in range(5):
            jeu.gerer_evenements()
            jeu.mettre_a_jour(1 / 60)
            jeu.dessiner()
        jeu.lancer_mission(0)
        self.assertEqual(jeu.etat, "jeu")
        temps = jeu.partie.temps
        for _ in range(10):
            jeu.gerer_evenements()
            jeu.mettre_a_jour(1 / 60)
            jeu.dessiner()
        self.assertLess(jeu.partie.temps, temps)
        jeu.actif = False


if __name__ == "__main__":
    unittest.main()

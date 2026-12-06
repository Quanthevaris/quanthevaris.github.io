"""Contrôles statiques du jeu SLEEP, MY LITTLE ONE : python3 _maintenance/test-sleep.py.

Vérifie le lanceur et le jeu HTML embarqué, sans ouvrir de navigateur ni de serveur.
"""
import base64
import importlib.util
import re
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'assets/jeux/SLEEP_MY_LITTLE_ONE.py'


def charger():
    spec = importlib.util.spec_from_file_location('sleep', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    html = zlib.decompress(base64.b64decode(module._GAME_DATA)).decode('utf-8')
    return module, html


class SleepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module, cls.html = charger()

    def test_constantes_et_edition(self):
        self.assertEqual(self.module.GAME_NAME, 'SLEEP, MY LITTLE ONE')
        self.assertEqual(self.module.VERSION, '1.0')
        self.assertTrue(self.module.EDITION)

    def test_avertissement_premier_lancement(self):
        self.assertIn('id="avertissement-initial"', self.html)
        self.assertIn('id="avertissement-continuer"', self.html)
        self.assertIn('role="dialog"', self.html)
        # Texte officiel de mise en garde (décret 96-360), reproduit tel quel.
        for extrait in ("Avertissement sur l’épilepsie",
                        "décret n° 96-360 du 23 avril 1996",
                        "Évitez de jouer si vous êtes fatigué ou si vous manquez de sommeil",
                        "consultez votre médecin avant toute utilisation"):
            self.assertIn(extrait, self.html)
        self.assertIn("Avertissement de contenu", self.html)
        self.assertIn("réduire les mouvements", self.html)

    def test_hors_ligne_sans_url_externe(self):
        self.assertIsNone(re.search(r'https?://', self.html))
        self.assertIn('<canvas id="jeu"', self.html)
        self.assertIn('lang="fr"', self.html)

    def test_stockage_local_limite_aux_options(self):
        # Clés déclarées comme constantes CLE_* dans le jeu.
        cles = set(v for _, v in re.findall(r"const\s+(CLE_[A-Z_]+)\s*=\s*['\"]([^'\"]+)", self.html))
        # Éventuels littéraux passés directement à localStorage.
        cles |= set(re.findall(r"localStorage\.(?:get|set)Item\(\s*['\"]([^'\"]+)", self.html))
        # Seules les options et le marqueur d'avertissement sont stockés.
        attendues = {'sleep_my_little_one_options_v2', 'sleep_my_little_one_notice_v1'}
        self.assertTrue(cles <= attendues, cles)
        self.assertIn('sleep_my_little_one_options_v2', cles)

    def test_serveur_local_boucle_uniquement(self):
        texte = SOURCE.read_text(encoding='utf-8')
        self.assertIn('127.0.0.1', texte)
        self.assertIn('SLEEP_AUTOTEST', texte)
        self.assertNotIn('0.0.0.0', texte)


if __name__ == '__main__':
    unittest.main(verbosity=2)

"""Contrôles internes des fiches, téléchargements et ressources publiées.

Aucun réseau. On vérifie la cohérence des informations affichées avec les
fichiers présents, les liens vers les pages de détail et les projets réellement
retirés. Le rendu et le comportement des lecteurs locaux sont contrôlés par les
tests navigateur de `_maintenance/`.
"""
import hashlib
import re
import unittest
from pathlib import Path
from zipfile import ZipFile

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]

LICENCE_MIRRORYN = ROOT / 'assets/jeux/LICENCE-MIRRORYN.txt'
FICHE_MIRRORYN = ROOT / 'assets/jeux/MIRRORYN-fiche.txt'
ARCHIVES = ('MIRRORYN_Windows64.zip', 'MIRRORYN_Linux64.zip')

# Pages retirées du site ; la fiche MIRRORYN reste la seule fiche de jeu détaillée ici.
PAGES_RETIREES = (
    'atelier.html',
    'carnet/mirroryn-cellule-01.html',
    'carnet/publier-un-executable.html',
)

CAPTURES = ('mirroryn-cellule', 'mirroryn-reflet')


class PagesNouvellesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.textes = {chemin.name: chemin.read_text() for chemin in ROOT.glob('*.html')}

    # ------------------------------------------------------------- MIRRORYN
    def test_mirroryn_reste_documente_sur_le_catalogue(self):
        """La carte de MIRRORYN ouvre sa fiche, où les deux téléchargements restent disponibles."""
        jeux = self.textes['jeux.html']
        detail = self.textes['mirroryn.html']
        self.assertIn('MIRRORYN — Cellule 01', jeux)
        self.assertIn('href="/mirroryn.html"', jeux)
        self.assertIn('Découvrir le jeu', jeux)
        for archive in ARCHIVES:
            with self.subTest(archive=archive):
                self.assertIn(f'/assets/jeux/{archive}', detail)
                self.assertNotIn(f'/assets/jeux/{archive}', jeux)

    def test_mirroryn_licence_coherente(self):
        """Les conditions du jeu et les notices amont sont distinctes et accessibles."""
        self.assertTrue(LICENCE_MIRRORYN.is_file())
        licence = LICENCE_MIRRORYN.read_text()
        self.assertIn('MIT', licence)
        self.assertIn('MIRRORYN', licence)
        notice = ROOT / 'assets/jeux/LICENCES-TIERS-MIRRORYN.txt'
        godot_license = ROOT / 'assets/jeux/GODOT-LICENSE-4.7.2.txt'
        godot_copyright = ROOT / 'assets/jeux/GODOT-COPYRIGHT-4.7.2.txt'
        self.assertTrue(notice.is_file())
        self.assertGreater(godot_license.stat().st_size, 1_000)
        self.assertGreater(godot_copyright.stat().st_size, 90_000)
        texte_notice = notice.read_text()
        self.assertIn('4.7.2-stable', texte_notice)
        self.assertIn('pas une nomenclature (SBOM)', texte_notice)
        self.assertIn('4.7.2', self.textes['mirroryn.html'])
        self.assertIn('/assets/jeux/LICENCES-TIERS-MIRRORYN.txt', self.textes['mirroryn.html'])
        self.assertIn('GODOT-LICENSE-4.7.2.txt', texte_notice)
        self.assertIn('GODOT-COPYRIGHT-4.7.2.txt', texte_notice)

    def test_mirroryn_captures_du_jeu_reelles(self):
        """Les images MIRRORYN employées par le site sont les vraies captures."""
        for fichier in ('jeux.html', 'mirroryn.html'):
            with self.subTest(page=fichier):
                texte = self.textes[fichier]
                self.assertIn('mirroryn/mirroryn-', texte)
                self.assertNotIn('prototype-', texte)
                self.assertNotIn('ne sont pas des captures', texte)
        for base in CAPTURES:
            for extension in ('.jpg', '.webp'):
                chemin = ROOT / 'assets/img/mirroryn' / f'{base}{extension}'
                with self.subTest(image=chemin.name):
                    self.assertTrue(chemin.is_file())
                    self.assertGreater(chemin.stat().st_size, 10_000)

    # ------------------------------------------------------------- release
    def test_release_documentee(self):
        """La fiche et les archives décrivent la version 1.0."""
        texte = self.textes['mirroryn.html']
        # Les deux archives sont servies avec le site et leurs empreintes sont publiées.
        fiche = FICHE_MIRRORYN.read_text()
        for archive in ARCHIVES:
            chemin = ROOT / 'assets/jeux' / archive
            with self.subTest(archive=archive):
                self.assertTrue(chemin.is_file(), archive)
                empreinte = hashlib.sha256(chemin.read_bytes()).hexdigest()
                self.assertIn(empreinte, fiche, f'empreinte absente de la fiche : {archive}')
                self.assertIn(f'/assets/jeux/{archive}', texte)
        self.assertIn('Version 1.0', texte)
        self.assertIn('4 décembre 2026', texte)
        self.assertIn('/assets/jeux/LICENCE-MIRRORYN.txt', texte)
        self.assertIn('/assets/jeux/LICENCES-TIERS-MIRRORYN.txt', texte)

    # ------------------------------------------------------- fiche MIRRORYN
    def test_archives_mirroryn_ne_contiennent_que_le_programme(self):
        """Les archives livrées ne comportent aucun fichier annexe (LISEZMOI, etc.).

        Demande explicite : le téléchargement ne doit contenir que le jeu.
        """
        attendus = {
            'MIRRORYN_Windows64.zip': {'MIRRORYN.exe'},
            'MIRRORYN_Linux64.zip': {'MIRRORYN.x86_64'},
        }
        for archive, contenu in attendus.items():
            chemin = ROOT / 'assets' / 'jeux' / archive
            with self.subTest(archive=archive), ZipFile(chemin) as z:
                self.assertEqual(set(z.namelist()), contenu, archive)
                for nom in z.namelist():
                    self.assertNotIn('LISEZMOI', nom.upper(), archive)
                    self.assertNotIn('README', nom.upper(), archive)

    def test_pdfs_presents_lisibles_et_compteurs_verifies(self):
        """Les trois lecteurs pointent vers des PDF valides dont les pages et poids concordent."""
        attendus = {
            'assistant-ia.html': ('assets/pdf/assistant-ia-guide.pdf', 50, '0,57'),
            'esquive-en-pixels.html': ('assets/pdf/esquive-en-pixels-guide.pdf', 25, '0,58'),
        }
        for page, (fichier, nombre_pages, taille_affichee) in attendus.items():
            chemin = ROOT / fichier
            with self.subTest(page=page):
                self.assertTrue(chemin.is_file(), fichier)
                self.assertGreater(chemin.stat().st_size, 10_000)
                self.assertTrue(chemin.read_bytes().startswith(b'%PDF-'), fichier)
                lecteur = PdfReader(chemin)
                self.assertFalse(lecteur.is_encrypted, fichier)
                self.assertEqual(len(lecteur.pages), nombre_pages, fichier)
                self.assertIn(taille_affichee, self.textes[page], f'taille affichée incohérente : {page}')

    def test_pdfs_sans_metadonnees_logicielles(self):
        """Les PDF publiés n'exposent ni logiciel de production ni date de modification."""
        for fichier in ('assets/pdf/esquive-en-pixels-guide.pdf', 'assets/pdf/assistant-ia-guide.pdf',
                        'guide-assistant-ia.pdf'):
            with self.subTest(fichier=fichier):
                info = PdfReader(ROOT / fichier).metadata or {}
                for cle in ('/Producer', '/Creator', '/ModDate', '/Trapped'):
                    self.assertNotIn(cle, info, cle)
        self.assertEqual((ROOT / 'assets/pdf/assistant-ia-guide.pdf').read_bytes(),
                         (ROOT / 'guide-assistant-ia.pdf').read_bytes())

    # ------------------------------------------------------------- catalogue
    def test_chaque_jeu_du_catalogue_a_un_telechargement_reel(self):
        """La fiche MIRRORYN liée au catalogue propose ses deux archives réelles."""
        jeux = self.textes['jeux.html']
        detail = self.textes['mirroryn.html']
        self.assertIn('href="/mirroryn.html"', jeux)
        archives = re.findall(r'href="(/assets/jeux/[^"]+\.zip)"', detail)
        self.assertEqual(set(archives), {f'/assets/jeux/{nom}' for nom in ARCHIVES})
        for lien in archives:
            with self.subTest(lien=lien):
                self.assertTrue((ROOT / lien.lstrip('/')).is_file(), lien)
        # Fichiers directement exécutables proposés par les fiches de jeu.
        for page in ('fission-arena.html', 'sleep-my-little-one.html'):
            for lien in re.findall(r'href="(/assets/jeux/[^"]+\.exe)"', self.textes[page]):
                with self.subTest(page=page, lien=lien):
                    self.assertTrue((ROOT / lien.lstrip('/')).is_file(), lien)

    # ------------------------------------------------------- pages retirées
    def test_pages_retirees_absentes_et_non_liees(self):
        """Les pages écartées n'existent plus et plus aucun fichier n'y renvoie."""
        for nom in PAGES_RETIREES:
            with self.subTest(page=nom):
                self.assertFalse((ROOT / nom).exists(), nom)
        for fichier, texte in self.textes.items():
            for nom in PAGES_RETIREES:
                with self.subTest(fichier=fichier, cible=nom):
                    self.assertNotIn(f'href="/{nom}"', texte)
                    self.assertNotIn(f'href="{nom}"', texte)

    def test_sitemap_ne_liste_que_des_pages_existantes(self):
        sitemap = (ROOT / 'sitemap.xml').read_text()
        self.assertNotIn('404.html', sitemap)
        for nom in PAGES_RETIREES:
            with self.subTest(page=nom):
                self.assertNotIn(f'quanthevaris.github.io/{nom}', sitemap)
        self.assertIn('quanthevaris.github.io/', sitemap)

    def test_navigation_commune(self):
        """La navigation ne propose que des pages qui existent."""
        for fichier, texte in self.textes.items():
            for cible in re.findall(r'<li><a href="(/[a-z-]+\.html)">', texte):
                with self.subTest(fichier=fichier, cible=cible):
                    self.assertTrue((ROOT / cible.lstrip('/')).is_file(), cible)


if __name__ == '__main__':
    unittest.main(verbosity=2)

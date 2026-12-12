"""Contrôles internes des fiches, téléchargements et ressources publiées.

Aucun réseau. On vérifie la cohérence des informations affichées avec les
fichiers présents, les liens vers les pages de détail et les projets réellement
retirés. Le rendu et le comportement des lecteurs locaux sont contrôlés par les
tests navigateur de `_maintenance/`.
"""
import hashlib
import json
import re
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]

LICENCE_MIRRORYN = ROOT / 'assets/jeux/LICENCE-MIRRORYN.txt'
FICHE_MIRRORYN = ROOT / 'assets/jeux/MIRRORYN-fiche.txt'
GUIDE = ROOT / 'assets/pdf/dans-le-viseur-guide.pdf'
KIT_GUIDE = ROOT / 'assets/code/dans-le-viseur-kit.zip'
ARCHIVES = ('MIRRORYN_Windows64.zip', 'MIRRORYN_Linux64.zip')

# Pages retirées du site ; les fiches MIRRORYN et Dans le viseur sont désormais actives.
PAGES_RETIREES = (
    'atelier.html',
    'carnet/mirroryn-cellule-01.html',
    'carnet/dans-le-viseur-20-etapes.html',
    'carnet/publier-un-executable.html',
)

CAPTURES = ('mirroryn-cellule', 'mirroryn-reflet', 'mirroryn-prism', 'mirroryn-menu')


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

    # ---------------------------------------------------------------- release
    def test_publieur_release_verifie_les_notes_formatees(self):
        """Le validateur accepte les séparateurs de milliers sans manquer une notice négative."""
        fonctions = runpy.run_path(str(ROOT / '_maintenance/publier-release-mirroryn.py'))
        verifier_notes = fonctions['verifier_notes']
        notes = (ROOT / '_maintenance/notes-release-mirroryn.md').read_text()
        for archive in ARCHIVES:
            verifier_notes(notes, ROOT / 'assets/jeux' / archive)
        notes_taille_incorrecte = notes.replace('38 103 774', '38 103 773', 1)
        with self.assertRaisesRegex(ValueError, 'taille'):
            verifier_notes(notes_taille_incorrecte, ROOT / 'assets/jeux' / ARCHIVES[0])

    def test_publieur_release_lit_etat_brouillon(self):
        """La lecture demande le champ nécessaire pour ne publier qu'un brouillon complet."""
        fonctions = runpy.run_path(str(ROOT / '_maintenance/publier-release-mirroryn.py'))
        resultat = SimpleNamespace(
            returncode=0,
            stdout='{"assets": [], "body": "", "isDraft": true, "url": "https://example.test/release"}',
            stderr='',
        )
        with patch.object(fonctions['subprocess'], 'run', return_value=resultat) as executer:
            release = fonctions['lire_release']()
        self.assertTrue(release['isDraft'])
        commande = executer.call_args.args[0]
        self.assertIn('isDraft', commande[-1])

    def test_release_documentee(self):
        """La fiche, les archives et la Release publique décrivent la version 1.0."""
        texte = self.textes['mirroryn.html']
        url_release = 'https://github.com/Quanthevaris/quanthevaris.github.io/releases/tag/mirroryn-cellule-01'
        # Les deux archives sont servies avec le site et leurs empreintes sont publiées.
        fiche = FICHE_MIRRORYN.read_text()
        for archive in ARCHIVES:
            chemin = ROOT / 'assets/jeux' / archive
            with self.subTest(archive=archive):
                self.assertTrue(chemin.is_file(), archive)
                empreinte = hashlib.sha256(chemin.read_bytes()).hexdigest()
                self.assertIn(empreinte, fiche, f'empreinte absente de la fiche : {archive}')
                self.assertIn(f'/assets/jeux/{archive}', texte)
        self.assertIn(url_release, texte)
        self.assertIn('Version 1.0', texte)
        self.assertIn('4 décembre 2026', texte)
        self.assertIn('/assets/jeux/LICENCE-MIRRORYN.txt', texte)
        self.assertIn('/assets/jeux/LICENCES-TIERS-MIRRORYN.txt', texte)
        self.assertIn(url_release, fiche)
        notes = (ROOT / '_maintenance/notes-release-mirroryn.md').read_text()
        self.assertIn('https://quanthevaris.github.io/jeux.html', notes)
        self.assertIn('https://github.com/godotengine/godot/blob/4.7.2-stable/COPYRIGHT.txt', notes)
        self.assertIn('Si les assets manquent sous cette Release', notes)
        self.assertIn('Ces notices ne constituent pas une nomenclature', notes)
        self.assertNotIn('https://quanthevaris.github.io/mirroryn.html', notes)
        self.assertIn('Toute archive jointe à cette Release doit être une copie identique', notes)
        self.assertNotIn('Les deux fichiers joints', notes)

    # ------------------------------------------------------- guide du viseur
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
            'dans-le-viseur.html': ('assets/pdf/dans-le-viseur-guide.pdf', 76, '0,95'),
            'assistant-ia.html': ('assets/pdf/assistant-ia-guide.pdf', 50, '0,57'),
            'esquive-en-pixels.html': ('assets/pdf/esquive-en-pixels-guide.pdf', 25, '0,59'),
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
                if page == 'dans-le-viseur.html':
                    self.assertFalse(lecteur.metadata.producer)
                    self.assertIsNone(lecteur.metadata.modification_date)
                self.assertIn(taille_affichee, self.textes[page], f'taille affichée incohérente : {page}')

    def test_guide_viseur_livre_pdf_et_kit_complet(self):
        """La fiche renvoie au PDF et au kit de jeu, sans annoncer d'outils de vérification."""
        guides = self.textes['guides.html']
        detail = self.textes['dans-le-viseur.html']
        self.assertIn('Dans le viseur', guides)
        self.assertIn('href="/dans-le-viseur.html"', guides)
        self.assertIn('Voir le guide', guides)
        self.assertIn('/assets/pdf/dans-le-viseur-guide.pdf', detail)
        import hashlib
        version = hashlib.sha256(GUIDE.read_bytes()).hexdigest()[:12]
        self.assertEqual(detail.count('/assets/pdf/dans-le-viseur-guide.pdf?v=' + version), 5)
        self.assertNotIn('/assets/pdf/dans-le-viseur-guide.pdf\"', detail)
        self.assertIn('/assets/code/dans-le-viseur-kit.zip', detail)
        carte = re.search(
            r'<article\b(?=[^>]*\bid=["\']viseur["\'])[^>]*>.*?</article>',
            guides,
            re.IGNORECASE | re.DOTALL,
        )
        self.assertIsNotNone(carte, 'carte Dans le viseur absente du catalogue')
        for texte in (carte.group(), detail):
            self.assertNotRegex(texte.lower(), r'\b(?:tests?|unittest|automatis[ée]s?)\b')

        modules = {'main.py', 'config.py', 'decor.py', 'viseur.py', 'cibles.py',
                   'balistique.py', 'missions.py', 'partie.py', 'interface.py',
                   'audio.py', 'sauvegarde.py'}
        with ZipFile(ROOT / 'assets/code/dans-le-viseur-kit.zip') as z:
            noms = {n.split('/', 1)[1] for n in z.namelist()}
            self.assertTrue(modules <= noms, sorted(modules - noms))
            self.assertNotIn('test_viseur.py', noms)
            self.assertIn('requirements.txt', noms)
            for attendu in ('assets/images/cible.png', 'assets/images/drone.png',
                            'assets/sons/tir.wav', 'assets/sons/musique.wav',
                            'assets/polices/inter-regular.ttf', 'assets/polices/inter-bold.ttf',
                            'assets/polices/Inter-LICENSE.txt'):
                self.assertIn(attendu, noms)
            self.assertFalse([n for n in noms if '__pycache__' in n or n.endswith('.pyc')])
            self.assertNotIn('sauvegarde.json', noms)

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

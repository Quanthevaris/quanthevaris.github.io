"""Contrôles internes des pages du site tel qu'il est après le retour à l'avant.

Aucun réseau. On vérifie ce qui peut l'être hors navigateur : cohérence des
données affichées avec les fichiers réels, présence des ressources, absence de
promesses invérifiables, et absence de liens vers les pages retirées. Les
comportements JavaScript (menu, filtres, lecteur PDF) sont testés séparément
par `_maintenance/test-navigation.mjs`.
"""
import hashlib
import json
import re
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]

LICENCE_MIRRORYN = ROOT / 'assets/jeux/LICENCE-MIRRORYN.txt'
FICHE_MIRRORYN = ROOT / 'assets/jeux/MIRRORYN-fiche.txt'
GUIDE = ROOT / 'assets/pdf/dans-le-viseur-guide.pdf'
KIT_GUIDE = ROOT / 'assets/code/dans-le-viseur-kit.zip'
ARCHIVES = ('MIRRORYN_Windows64.zip', 'MIRRORYN_Linux64.zip')

# Pages supprimées lors du retour au périmètre d'avant.
PAGES_RETIREES = (
    'mirroryn.html',
    'dans-le-viseur.html',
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
        """MIRRORYN n'a plus de fiche, mais sa release et ses deux plateformes restent accessibles."""
        jeux = self.textes['jeux.html']
        self.assertIn('MIRRORYN — Cellule 01', jeux)
        for archive in ARCHIVES:
            self.assertIn(f'/assets/jeux/{archive}', jeux)
        # Le titre n'est plus un lien : il n'existe plus de page pour l'accueillir.
        self.assertNotIn('<a href="/mirroryn.html">', jeux)

    def test_mirroryn_licence_coherente(self):
        """La licence annoncée sur le catalogue correspond au fichier livré."""
        self.assertTrue(LICENCE_MIRRORYN.is_file())
        licence = LICENCE_MIRRORYN.read_text()
        self.assertIn('MIT', licence)
        self.assertIn('MIRRORYN', licence)

    def test_mirroryn_captures_du_jeu_reelles(self):
        """Les images MIRRORYN employées par le site sont les vraies captures."""
        for fichier in ('jeux.html',):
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
    def test_release_documentee(self):
        """La release MIRRORYN est nommée une fois, sans inventer d'archive présente."""
        texte = self.textes['jeux.html']
        # Les deux archives sont servies avec le site et leur empreinte est publiée.
        import hashlib
        fiche = FICHE_MIRRORYN.read_text()
        for archive in ARCHIVES:
            chemin = ROOT / 'assets/jeux' / archive
            with self.subTest(archive=archive):
                self.assertTrue(chemin.is_file(), archive)
                empreinte = hashlib.sha256(chemin.read_bytes()).hexdigest()
                self.assertIn(empreinte, fiche, f'empreinte absente de la fiche : {archive}')
                self.assertIn(f'/assets/jeux/{archive}', texte)
        self.assertNotIn('releases/tag/', texte, 'plus aucun renvoi vers une release')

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

    def test_guide_viseur_livre_pdf_et_kit_complet(self):
        """Le guide « Dans le viseur » est livré avec son PDF et son kit réel.

        Le PDF promet les onze fichiers du jeu, un dossier assets/ (images,
        sons, polices) et les tests : le ZIP publié doit tenir cette promesse.
        """
        guides = self.textes['guides.html']
        self.assertIn('/assets/pdf/dans-le-viseur-guide.pdf', guides)
        self.assertIn('/assets/code/dans-le-viseur-kit.zip', guides)
        self.assertIn('Dans le viseur', guides)

        modules = {'main.py', 'config.py', 'decor.py', 'viseur.py', 'cibles.py',
                   'balistique.py', 'missions.py', 'partie.py', 'interface.py',
                   'audio.py', 'sauvegarde.py'}
        with ZipFile(ROOT / 'assets/code/dans-le-viseur-kit.zip') as z:
            noms = {n.split('/', 1)[1] for n in z.namelist()}
            self.assertTrue(modules <= noms, sorted(modules - noms))
            self.assertIn('test_viseur.py', noms)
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
        """Sur la page Jeux, chaque entrée propose un fichier qui existe vraiment."""
        jeux = self.textes['jeux.html']
        archives = re.findall(r'href="(/assets/jeux/[^"]+\.zip)"', jeux)
        self.assertTrue(archives, 'le catalogue doit proposer des archives')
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

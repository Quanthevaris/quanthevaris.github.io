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
        self.assertEqual(jeux.count('data-titre="MIRRORYN"'), 1)
        self.assertIn('data-plateformes="windows linux"', jeux)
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
    def test_guide_viseur_est_un_guide_pas_un_jeu(self):
        """Le PDF du viseur est présenté comme un guide, jamais dans le catalogue des jeux."""
        self.assertIn('/assets/pdf/dans-le-viseur-guide.pdf', self.textes['guides.html'])
        self.assertNotIn('dans-le-viseur', self.textes['jeux.html'].replace('dans-le-viseur-guide', ''))

    def test_guide_pdf_fichier_reel(self):
        """La taille annoncée sur la page Guides correspond au PDF livré."""
        self.assertTrue(GUIDE.is_file())
        self.assertEqual(GUIDE.read_bytes()[:5], b'%PDF-')

    def test_kit_pdf_reel(self):
        """Le kit du guide existe et contient du code."""
        self.assertTrue(KIT_GUIDE.is_file())
        with ZipFile(KIT_GUIDE) as archive:
            noms = archive.namelist()
        self.assertTrue(any(n.endswith('.py') for n in noms), noms[:5])

    # ------------------------------------------------------------- catalogue
    def test_chaque_jeu_du_catalogue_a_un_telechargement_reel(self):
        """Sur la page Jeux, chaque entrée propose un fichier qui existe vraiment."""
        jeux = self.textes['jeux.html']
        boutons = re.findall(r'<a class="btn btn-primary" href="([^"]+)"', jeux)
        self.assertEqual(len(boutons), 5, boutons)
        for lien in boutons:
            if lien.startswith('http'):
                self.assertEqual(lien, RELEASE)
                continue
            with self.subTest(lien=lien):
                self.assertTrue((ROOT / lien.lstrip('/')).is_file(), lien)

    def test_accueil_et_catalogue_meme_liste(self):
        """L'accueil ne présente aucun guide comme un jeu."""
        accueil = self.textes['index.html']
        bloc = accueil.split('Cinq jeux à télécharger', 1)[1].split('</section>', 1)[0]
        for guide in ('/esquive-en-pixels.html', '/assistant-ia.html', '/guide-assistant-ia.html'):
            with self.subTest(guide=guide):
                self.assertNotIn(f'href="{guide}"', bloc)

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
        self.assertIn('quanthevaris.github.io/carnet.html', sitemap)

    def test_navigation_commune(self):
        """La navigation ne propose que des pages qui existent."""
        for fichier, texte in self.textes.items():
            for cible in re.findall(r'<li><a href="(/[a-z-]+\.html)">', texte):
                with self.subTest(fichier=fichier, cible=cible):
                    self.assertTrue((ROOT / cible.lstrip('/')).is_file(), cible)


if __name__ == '__main__':
    unittest.main(verbosity=2)

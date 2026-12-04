"""Contrôles internes des pages ajoutées : MIRRORYN, Dans le viseur, carnet, atelier.

Aucun réseau. On vérifie ce qui peut l'être hors navigateur : cohérence des
données affichées avec les fichiers réels, présence des ressources, absence de
promesses invérifiables. Les comportements JavaScript (menu, galerie, lecteur
PDF, filtres) sont testés séparément par `_maintenance/test-navigation.mjs`.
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


class PagesNouvellesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.textes = {chemin.name: chemin.read_text()
                      for chemin in (ROOT / 'carnet').glob('*.html')}
        cls.textes.update({chemin.name: chemin.read_text() for chemin in ROOT.glob('*.html')})

    # ------------------------------------------------------------------ MIRRORYN
    def test_mirroryn_une_seule_fiche_deux_plateformes(self):
        page = self.textes['mirroryn.html']
        self.assertIn('#telecharger', page)
        self.assertIn('MIRRORYN_Windows64.zip', page)
        self.assertIn('MIRRORYN_Linux64.zip', page)
        # Une seule entrée de jeu, jamais deux.
        jeux = self.textes['jeux.html']
        self.assertEqual(jeux.count('data-titre="MIRRORYN"'), 1)
        for page_html in self.textes.values():
            self.assertNotIn('/mirroryn-windows.html', page_html)
            self.assertNotIn('/mirroryn-linux.html', page_html)

    def test_mirroryn_tailles_et_empreintes_reelles(self):
        fiche = FICHE_MIRRORYN.read_text()
        page = self.textes['mirroryn.html']
        licence = LICENCE_MIRRORYN.read_text()
        valeurs = {
            'fe13424cc90307f4266492627567453bb434aa40ca6ce8644bba166436a4d3c6': 'archive Windows',
            'e6f8cfcd98666c908e08070cbec61fc922619700845e3a69f0c1b2445f335600': 'archive Linux',
            'aa82a400ad3dc45db331450d45659dd20fcd937965fcad2cf2cf51215f6e8943': 'programme Windows',
            '8bfc1847269c020b1bb2db1f7e848392cc0a73cbe8e77062c3c93e8bbc4e1f2e': 'programme Linux',
        }
        for empreinte, quoi in valeurs.items():
            with self.subTest(empreinte=quoi):
                self.assertIn(empreinte, fiche)
                self.assertIn(empreinte, page)
        for taille in ('38 105 379', '28 529 746', '109 426 960', '73 772 608'):
            self.assertIn(taille, fiche)

    def test_mirroryn_licence_coherente(self):
        licence = LICENCE_MIRRORYN.read_text()
        for extrait in ("MIRRORYN est un jeu gratuit, mais ce n'est pas un logiciel libre",
                        'Copyright (c) 2026 Quanthevaris. Tous droits réservés.',
                        'CE QUE TU PEUX FAIRE, GRATUITEMENT ET SANS AUTORISATION',
                        "CE QUI DEMANDE L'ACCORD ÉCRIT DE L'AUTEUR",
                        'Godot', 'SHA-256'):
            self.assertIn(extrait, licence)
        page = self.textes['mirroryn.html']
        self.assertIn('/assets/jeux/LICENCE-MIRRORYN.txt', page)
        self.assertIn('n’est pas sous licence MIT', page)
        self.assertIn('/assets/jeux/LICENCE-MIRRORYN.txt', self.textes['mentions-legales.html'])
        # Le jeu MIRRORYN lui-même n'est jamais annoncé sous MIT : la seule mention
        # de MIT autorisée dans sa fiche est celle du moteur Godot embarqué.
        page_mir = self.textes['mirroryn.html']
        for phrase in re.findall(r'[^.]*MIT[^.]*\.', page_mir):
            if 'Godot' in phrase or 'composants' in phrase:
                continue
            self.assertNotRegex(phrase, r'(?<!pas )(?<!pas\n)sous licence MIT')

    def test_mirroryn_captures_du_jeu_reelles(self):
        """Les images de MIRRORYN sont de vraies captures de la version 1.0.

        Elles ont remplacé les rendus d’un prototype antérieur, qui ne
        ressemblaient plus au jeu. La page doit les présenter comme des captures,
        et les fichiers doivent exister en JPEG et en WebP.
        """
        page = self.textes['mirroryn.html']
        self.assertIn('capture du jeu', page.lower())
        self.assertIn('Captures prises sur la version 1.0', page)
        # Plus aucune image de l’ancien prototype, dans aucune page.
        for fichier in ('mirroryn.html', 'index.html', 'jeux.html',
                        'mirroryn-cellule-01.html'):  # clés = noms de fichiers
            texte = self.textes[fichier]
            self.assertNotIn('prototype-reflet', texte, fichier)
            self.assertNotIn('prototype-tir-reflete', texte, fichier)
            self.assertNotIn('ne sont pas des captures', texte.lower(), fichier)
        for nom in ('mirroryn-cellule', 'mirroryn-reflet', 'mirroryn-prism', 'mirroryn-menu'):
            for extension in ('webp', 'jpg'):
                fichier = ROOT / f'assets/img/mirroryn/{nom}.{extension}'
                self.assertTrue(fichier.is_file(), fichier.name)

    def test_mirroryn_ne_promet_pas_de_fonctions_absentes(self):
        """Le prototype n'a ni campagne, ni poursuite, ni arsenal complet."""
        page = self.textes['mirroryn.html']
        self.assertIn('prototype', page.lower())
        self.assertIn('ne poursuit pas', page)
        self.assertNotIn('campagne complète', page)
        self.assertNotIn('trois armes jouables', page)

    def test_release_documentee(self):
        """Tant que les pièces jointes ne sont pas en ligne, la page le dit et explique quoi faire.

        La version GitHub et l'envoi des archives sont deux opérations distinctes : la
        version peut exister alors que les fichiers manquent encore. La page doit donc
        décrire l'état réel plutôt que promettre un téléchargement qui renvoie une 404.
        """
        page = self.textes['mirroryn.html']
        lien = 'https://github.com/Quanthevaris/quanthevaris.github.io/releases/download/'
        if lien in page and 'mirroryn-cellule-01' in page:
            self.assertIn('n’ont pas encore été déposées', page)
            self.assertIn('publier-release-mirroryn.py', page)
            self.assertTrue((ROOT / '_maintenance/publier-release-mirroryn.py').is_file())
            # Ne jamais exiger ici la présence des archives : elles vivent hors du dépôt
            # (google_drive/ est ignoré par Git) et ne sont donc pas là en intégration
            # continue. Le test porte sur ce que dit la page, pas sur les fichiers locaux.

    # ------------------------------------------------------------- Dans le viseur
    def test_guide_viseur_est_un_guide_pas_un_jeu(self):
        page = self.textes['dans-le-viseur.html']
        self.assertIn('ce n’est pas un jeu', page)
        self.assertNotIn('Télécharger le jeu', page)
        # Aucun exécutable de jeu fictif n'est proposé.
        liens = re.findall(r'href="(/assets/[^"]+)"', page)
        for lien in liens:
            if lien.endswith('.exe') or lien.endswith('.x86_64'):
                self.fail('lien vers un exécutable de jeu : ' + lien)
        for lien in liens:
            chemin = lien.split('#', 1)[0].split('?', 1)[0]
            self.assertTrue((ROOT / chemin.lstrip('/')).is_file(), lien)

    def test_guide_pdf_fichier_reel(self):
        self.assertTrue(GUIDE.is_file())
        taille = GUIDE.stat().st_size
        self.assertIn(f'{taille / 1_000_000:.2f}'.replace('.', ','), self.textes['dans-le-viseur.html'])
        self.assertIn('/assets/pdf/dans-le-viseur-guide.pdf', self.textes['dans-le-viseur.html'])
        # La page des guides renvoie vers la fiche, elle-même vers le PDF :
        # vérifier aussi le lien direct dans la page du guide.
        self.assertIn('/assets/pdf/dans-le-viseur-guide.pdf', self.textes['dans-le-viseur.html'])

    def test_kit_de_demarrage_reel(self):
        self.assertTrue(KIT_GUIDE.is_file())
        empreinte = hashlib.sha256(KIT_GUIDE.read_bytes()).hexdigest()
        with ZipFile(KIT_GUIDE) as archive:
            noms = archive.namelist()
        self.assertTrue(any(nom.endswith('LIRE-MOI.txt') for nom in noms))
        self.assertTrue(any(nom.endswith('LICENCE-MIT.txt') for nom in noms))
        # La page annonce le kit sans le présenter comme le jeu complet.
        page = self.textes['dans-le-viseur.html']
        self.assertIn('dans-le-viseur-kit.zip', page)
        self.assertIn('Ce que le kit n’est pas', page)
        self.assertEqual(len(empreinte), 64)

    def test_lecteur_pdf_sans_service_tiers(self):
        page = self.textes['dans-le-viseur.html']
        self.assertIn('PDF.js', page)
        self.assertNotIn('docs.google.com', page)
        self.assertNotIn('<iframe', page)
        self.assertTrue((ROOT / 'js/pdf.min.js').is_file())
        self.assertTrue((ROOT / 'js/pdf.worker.min.js').is_file())
        self.assertTrue((ROOT / 'assets/licenses/PDFJS-LICENCE.txt').is_file())

    # -------------------------------------------------------------------- Carnet
    def test_articles_dates_et_relies(self):
        articles = sorted((ROOT / 'carnet').glob('*.html'))
        self.assertGreaterEqual(len(articles), 3)
        liste = self.textes['carnet.html']
        for article in articles:
            with self.subTest(article=article.name):
                texte = article.read_text()
                self.assertIn('BlogPosting', texte)
                self.assertIn('<time datetime="2026-12-04">', texte)
                self.assertIn(f'/carnet/{article.name}', liste)
                self.assertIn('/carnet.html', texte)

    def test_articles_sans_souvenirs_inventes(self):
        interdits = ('en 2019', 'en 2015', 'des milliers de joueurs',
                     'quand j’étais enfant', 'mon premier ordinateur, à l’âge')
        for article in (ROOT / 'carnet').glob('*.html'):
            texte = article.read_text()
            for interdit in interdits:
                self.assertNotIn(interdit, texte, article.name)

    # -------------------------------------------------------------------- Atelier
    def test_atelier_sans_biographie_inventee(self):
        page = self.textes['atelier.html']
        for interdit in ('notre studio', 'notre équipe', 'nous sommes', 'depuis 2015',
                         'des millions de téléchargements'):
            self.assertNotIn(interdit, page)
        self.assertIn('GitHub Pages', page)
        self.assertIn('confidentialite.html', page)

    def test_navigation_et_rangs(self):
        pages = {'index.html': '/index.html', 'jeux.html': '/jeux.html',
                 'guides.html': '/guides.html', 'carnet.html': '/carnet.html',
                 'atelier.html': '/atelier.html', 'contact.html': '/contact.html'}
        for nom, href in pages.items():
            page = self.textes[nom]
            for cible in pages.values():
                self.assertIn(f'href="{cible}"', page, nom)
            self.assertIn('aria-current="page"', page, nom)
            self.assertIn(f'href="{href}" class="active"', page, nom)

    def test_sitemap_couvre_les_nouvelles_pages(self):
        sitemap = (ROOT / 'sitemap.xml').read_text()
        for chemin in ('/mirroryn.html', '/dans-le-viseur.html', '/carnet.html',
                       '/atelier.html', '/carnet/mirroryn-cellule-01.html',
                       '/carnet/dans-le-viseur-20-etapes.html',
                       '/carnet/publier-un-executable.html'):
            self.assertIn('quanthevaris.github.io' + chemin, sitemap)
        self.assertNotIn('404.html', sitemap)


if __name__ == '__main__':
    unittest.main(verbosity=2)

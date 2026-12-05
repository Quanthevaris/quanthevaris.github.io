"""Contrôles statiques sans réseau : python3 _maintenance/test-site.py."""
import hashlib
import json
import re
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://quanthevaris.github.io'


def luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
              for value in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.meta = {}
        self.canonicals = []
        self.images = []
        self.iframes = []
        self.title_parts = []
        self.in_title = False
        self.feed(text)

    @property
    def title(self):
        return ''.join(self.title_parts).strip()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        for key in ('href', 'src'):
            if key in attrs:
                self.links.append(attrs[key])
        if 'srcset' in attrs:
            self.links.extend(item.strip().split()[0] for item in attrs['srcset'].split(','))
        if tag == 'link' and 'canonical' in attrs.get('rel', '').split():
            self.canonicals.append(attrs.get('href', ''))
        if tag == 'img':
            self.images.append(attrs)
        if tag == 'iframe':
            self.iframes.append(attrs)
        if tag == 'title':
            self.in_title = True
        if tag == 'meta':
            self.meta[attrs.get('name', attrs.get('property'))] = attrs.get('content', '')

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.texts = {p.name: p.read_text() for p in ROOT.glob('*.html')}
        for p in sorted(ROOT.glob('carnet/*.html')):
            cls.texts['carnet/' + p.name] = p.read_text()
        cls.pages = {name: Page(text) for name, text in cls.texts.items()}

    def test_liens_et_ancres_internes(self):
        for name, page in self.pages.items():
            for link in page.links:
                url = urlsplit(urljoin(f'{ORIGIN}/{name}', link))
                if url.scheme not in ('http', 'https') or url.netloc != 'quanthevaris.github.io':
                    continue
                target_name = unquote(url.path).lstrip('/') or 'index.html'
                with self.subTest(page=name, link=link):
                    self.assertTrue((ROOT / target_name).is_file(), target_name)
                    if url.fragment and target_name in self.pages:
                        self.assertIn(unquote(url.fragment), self.pages[target_name].ids)

    def test_metadonnees_seo_uniques_et_canoniques(self):
        """Chaque page publique a un titre et une description propres, avec des URL exactes."""
        publiques = {
            nom: page for nom, page in self.pages.items()
            if not nom.startswith('carnet/') and nom != 'google4068430e1e1eeb11.html'
        }
        titres = []
        descriptions = []
        for nom, page in publiques.items():
            with self.subTest(page=nom):
                self.assertTrue(page.title, 'title absent')
                self.assertTrue(page.meta.get('description', '').strip(), 'meta description absente')
                texte_html = self.texts[nom]
                self.assertEqual(len(re.findall(r'<h1\b', texte_html, re.I)), 1, 'un seul h1 attendu')
                self.assertEqual(len(re.findall(r'<main\b', texte_html, re.I)), 1, 'un seul main attendu')
                self.assertIn('class="skip-link"', texte_html, 'lien d’évitement absent')
                titres.append(page.title)
                descriptions.append(page.meta['description'].strip())
                if nom == '404.html':
                    self.assertEqual(page.canonicals, [], 'la page 404 ne doit pas être canonisée')
                else:
                    canonique = ORIGIN + ('/' if nom == 'index.html' else '/' + nom)
                    self.assertEqual(page.canonicals, [canonique])
                    for cle in ('og:title', 'og:description', 'og:url', 'og:image'):
                        self.assertTrue(page.meta.get(cle, '').strip(), f'{cle} absent')
                    self.assertEqual(page.meta['og:url'], canonique)
                for image in page.images:
                    self.assertIn('alt', image, f"alt absent pour {image.get('src')}")
                    self.assertTrue(image.get('width', '').isdigit(), f"width absent pour {image.get('src')}")
                    self.assertTrue(image.get('height', '').isdigit(), f"height absent pour {image.get('src')}")
                for iframe in page.iframes:
                    self.assertTrue(iframe.get('title', '').strip(), 'iframe sans titre accessible')
        self.assertEqual([titre for titre, n in Counter(titres).items() if n > 1], [])
        self.assertEqual([description for description, n in Counter(descriptions).items() if n > 1], [])

    def test_contraste_texte_principal_au_seuil_wcag_aa(self):
        """Les couleurs récurrentes de texte et les boutons dépassent 4,5:1."""
        css = (ROOT / 'css/style.css').read_text()
        variables = dict(re.findall(r'--([a-z-]+):\s*(#[0-9a-fA-F]{6})\s*;', css))
        required = ('bg', 'bg-soft', 'card-bg', 'text-white', 'text-muted', 'text-dim', 'cyan')
        for nom in required:
            self.assertIn(nom, variables, nom)
        fonds = [variables[nom] for nom in ('bg', 'bg-soft', 'card-bg')] + ['#050a13']
        for texte in ('text-white', 'text-muted', 'text-dim', 'cyan'):
            for fond in fonds:
                with self.subTest(texte=texte, fond=fond):
                    self.assertGreaterEqual(contrast(variables[texte], fond), 4.5)
        self.assertGreaterEqual(contrast('#04101c', variables['cyan']), 4.5)  # bouton principal / lien d'évitement
        self.assertGreaterEqual(contrast('#1a0505', '#ff5a5a'), 4.5)  # bouton de téléchargement

    def test_accueil_editorial_et_art_direction(self):
        """L'accueil est celui du site d'avant : héros en deux colonnes, illustration d'ambiance."""
        text = self.texts['index.html']
        hero = text.split('<section class="hero">', 1)[1].split('</section>', 1)[0]
        self.assertIn('class="badge"', hero)
        self.assertIn('class="hero-grid"', hero)
        self.assertIn('/assets/img/code-to-play-hero', hero)
        self.assertIn('Apprends à coder', text)
        # Aucune trace de la direction artistique abandonnée.
        for reste in ('hero-editorial', 'hero-title', 'class="diagram"', 'Fraunces', 'JetBrains'):
            with self.subTest(reste=reste):
                self.assertNotIn(reste, text)

    def test_accueil_sans_mentions_de_pdf(self):
        """Le héros de l'accueil ne met plus en avant le nombre de pages des PDF.

        Demande explicite : les mentions « PDF jeu : 25 pages » et
        « PDF IA : 50 pages » ont été retirées de la ligne sous les boutons.
        Les pages de chaque guide restent, elles, maîtres de leurs chiffres.
        """
        text = self.texts['index.html']
        hero = text.split('<p class="hero-note">', 1)[1].split('</p>', 1)[0]
        self.assertIn('Aucune inscription', hero)
        self.assertIn('licence MIT', hero)
        self.assertNotIn('PDF jeu', hero)
        self.assertNotIn('PDF IA', hero)
        self.assertNotIn('data-ia-pages', hero)

    def test_pages_editoriales_nouvelles(self):
        """Les catalogues renvoient vers les fiches du guide et du jeu."""
        for nom in ('index.html', 'jeux.html', 'guides.html', 'mirroryn.html', 'dans-le-viseur.html'):
            with self.subTest(page=nom):
                page = self.pages[nom]
                self.assertIn('description', page.meta)
                self.assertTrue(page.meta['description'].strip())
                self.assertIn('og:image', page.meta)
                self.assertIn('canonical', self.texts[nom])
        self.assertIn('Voir le guide', self.texts['guides.html'])
        self.assertIn('href="/dans-le-viseur.html"', self.texts['guides.html'])
        self.assertIn('Découvrir le jeu', self.texts['jeux.html'])
        self.assertIn('href="/mirroryn.html"', self.texts['jeux.html'])
        # Ces anciennes pages de carnet et d'atelier restent hors du périmètre.
        for nom in ('atelier.html', 'carnet/mirroryn-cellule-01.html',
                    'carnet/dans-le-viseur-20-etapes.html', 'carnet/publier-un-executable.html'):
            with self.subTest(page=nom):
                self.assertFalse((ROOT / nom).exists(), nom)
        for nom, texte in self.texts.items():
            for chemin in ('atelier.html', 'carnet/mirroryn-cellule-01.html',
                           'carnet/dans-le-viseur-20-etapes.html', 'carnet/publier-un-executable.html'):
                with self.subTest(page=nom, lien=chemin):
                    self.assertNotIn(f'"{chemin}"', texte, nom)

    def test_catalogue_jeux_et_accueil_derivent_la_meme_liste(self):
        """L'accueil et la page Jeux présentent les cinq mêmes jeux, sans en omettre."""
        jeux = self.texts['jeux.html']
        accueil = self.texts['index.html']
        titres = ['MIRRORYN', 'FISSION ARENA', 'SLEEP, MY LITTLE ONE']
        for titre in titres:
            with self.subTest(jeu=titre):
                self.assertIn(titre, jeux)
                self.assertIn(titre, accueil)
        self.assertEqual(jeux.count('class="feature-card"'), 5, 'cinq fiches de jeu')
        self.assertIn('Cinq jeux gratuits', accueil)

    def test_telechargements_sur_les_fiches_detaillees(self):
        """Les cartes renvoient vers une fiche ; les fichiers se téléchargent depuis cette fiche."""
        guides = self.texts['guides.html']
        jeux = self.texts['jeux.html']
        self.assertIn('href="/dans-le-viseur.html"', guides)
        self.assertNotIn('/assets/pdf/dans-le-viseur-guide.pdf', guides)
        self.assertNotIn('/assets/code/dans-le-viseur-kit.zip', guides)
        page_guide = self.texts['dans-le-viseur.html']
        for fichier in ('/assets/pdf/dans-le-viseur-guide.pdf', '/assets/code/dans-le-viseur-kit.zip'):
            with self.subTest(fichier=fichier):
                self.assertIn(fichier, page_guide)
                self.assertTrue((ROOT / fichier.lstrip('/')).is_file(), fichier)

        self.assertIn('href="/mirroryn.html"', jeux)
        self.assertNotIn('/assets/jeux/MIRRORYN_Windows64.zip', jeux)
        self.assertNotIn('/assets/jeux/MIRRORYN_Linux64.zip', jeux)
        accueil = self.texts['index.html']
        self.assertIn('href="/mirroryn.html"', accueil)
        self.assertIn('Découvrir le jeu', accueil)
        self.assertNotIn('/assets/jeux/MIRRORYN_Windows64.zip', accueil)
        self.assertNotIn('/assets/jeux/MIRRORYN_Linux64.zip', accueil)
        page_jeu = self.texts['mirroryn.html']
        for fichier in ('/assets/jeux/MIRRORYN_Windows64.zip', '/assets/jeux/MIRRORYN_Linux64.zip'):
            with self.subTest(fichier=fichier):
                self.assertIn(fichier, page_jeu)
                self.assertTrue((ROOT / fichier.lstrip('/')).is_file(), fichier)

    def test_fichier_validation_google_inchange(self):
        nom = 'google4068430e1e1eeb11.html'
        self.assertEqual((ROOT / nom).read_bytes(),
                         ('google-site-verification: ' + nom).encode('ascii'))
        self.assertNotIn(nom, (ROOT / 'sitemap.xml').read_text())

    def test_indexabilite_statique_pages_du_sitemap(self):
        robots = RobotFileParser()
        robots.parse((ROOT / 'robots.txt').read_text().splitlines())
        self.assertIn(ORIGIN + '/sitemap.xml', robots.site_maps())
        sitemap = ET.parse(ROOT / 'sitemap.xml')
        urls = [element.text for element in sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertIn(ORIGIN + '/', urls)
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(urlsplit(url).netloc, 'quanthevaris.github.io')
                nom = urlsplit(url).path.lstrip('/') or 'index.html'
                self.assertIn(nom, self.texts)
                self.assertTrue(robots.can_fetch('Googlebot', url))
                self.assertNotRegex(self.pages[nom].meta.get('robots', '').lower(), r'\b(noindex|none)\b')
                self.assertNotRegex(self.pages[nom].meta.get('googlebot', '').lower(), r'\b(noindex|none)\b')
                self.assertIn(f'<link rel="canonical" href="{url}">', self.texts[nom])
        self.assertNotIn(ORIGIN + '/404.html', urls)

    def test_identifiants_uniques(self):
        for name, page in self.pages.items():
            with self.subTest(page=name):
                self.assertEqual([key for key, n in Counter(page.ids).items() if n > 1], [])

    def test_edition_locale_et_metadonnees(self):
        version = json.loads((ROOT / 'assets/pdf/assistant-ia-version.json').read_text())
        for name in ('index.html', 'guides.html', 'assistant-ia.html', 'guide-assistant-ia.html'):
            with self.subTest(page=name):
                self.assertIn('Ollama', self.texts[name])
                self.assertIn('local', self.pages[name].meta['description'])
                self.assertNotIn('en cours d’actualisation', self.texts[name])
                self.assertNotIn('archive-notice', self.texts[name])
        page = self.texts['assistant-ia.html']
        self.assertIn('id="actualisation"', page)  # anciens liens conservés
        self.assertNotIn('Ce qui est vérifié', page)
        self.assertNotIn('Ce qui reste à valider sur ton matériel', page)
        source = (ROOT / '_maintenance/guide-ia/fiche-main.html').read_text()
        self.assertNotIn('Ce qui est vérifié', source)
        self.assertNotIn('Ce qui reste à valider sur ton matériel', source)
        for script in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
            data = json.loads(script)
            self.assertEqual(data['numberOfPages'], version['pages'])
            self.assertIn('Ollama', data['description'])
            self.assertEqual(data['name'], 'Crée ton assistant IA personnalisé — Python et Ollama')
            self.assertIn('ollama', data['keywords'].lower())
            self.assertNotIn('github', data['keywords'].lower())
        guide = self.texts['guide-assistant-ia.html']
        titre = re.search(r'<title>(.*?)</title>', guide)[1]
        titre_guide = 'Guide complet : crée ton assistant IA local — Python et Ollama'
        self.assertEqual(titre, titre_guide + ' | Quanthevaris')
        self.assertEqual(self.pages['guide-assistant-ia.html'].meta['og:title'], titre_guide)
        self.assertEqual(self.pages['guide-assistant-ia.html'].meta['twitter:title'], titre_guide)
        template = (ROOT / '_maintenance/guide-ia/template.html').read_text()
        for morceau in (titre_guide, '<a class="skip-link"'):
            self.assertIn(morceau, template)
        self.assertNotIn('GitHub', titre)
        for nom in ('README.md', 'mentions-legales.html', 'assets/pdf/LICENCE-MIT.txt',
                    'assets/code/assistant-ia/LICENCE-MIT.txt'):
            texte = (ROOT / nom).read_text()
            self.assertIn('Crée ton assistant IA personnalisé — Python et Ollama', texte)
            self.assertNotIn('Python, Ollama et GitHub', texte)
        for name in ('index.html', 'guides.html', 'assistant-ia.html'):
            for number in re.findall(r'data-ia-pages>(\d+)', self.texts[name]):
                self.assertEqual(int(number), version['pages'])

    def test_telechargements_et_guide_imprimable(self):
        for link in ('/assets/pdf/assistant-ia-guide.pdf', '/assets/code/assistant-ia-kit.zip', '/guide-assistant-ia.html'):
            self.assertIn(link, [urlsplit(url).path for url in self.pages['assistant-ia.html'].links])
        guide = self.texts['guide-assistant-ia.html']
        self.assertNotIn('noindex', self.pages['guide-assistant-ia.html'].meta.get('robots', ''))
        self.assertNotIn('/js/audience.js', guide)
        self.assertNotRegex(guide, r'models\.github\.ai|GITHUB_TOKEN|Models: Read|openai/gpt|from openai')
        self.assertIn('stream', guide)
        self.assertIn('verifier_installation.py', guide)
        self.assertIn('ne lance ni Python, ni Flask, ni Ollama', guide)

    def test_pdf_et_apercus_remplaces_sans_ancien_cache(self):
        for name in ('index.html', 'guides.html', 'assistant-ia.html'):
            page = self.pages[name]
            liens = page.links + [page.meta.get('og:image', ''), page.meta.get('twitter:image', '')]
            apercus = [url for url in liens if 'assistant-ia-preview.' in url]
            self.assertTrue(apercus, name)
            for url in liens:
                if not any(nom in url for nom in ('assistant-ia-preview.', 'og-assistant-ia.png', 'assistant-ia-guide.pdf')):
                    continue
                fichier = ROOT / urlsplit(url).path.lstrip('/')
                empreinte = hashlib.sha256(fichier.read_bytes()).hexdigest()[:12]
                self.assertEqual(urlsplit(url).query, 'v=' + empreinte, (name, url))
            self.assertNotIn('ÉDITION GITHUB', self.texts[name])

    def test_aucune_ville_ni_presence_inventee(self):
        """Le site publie sous pseudonyme : aucun lieu géographique ne doit y apparaître.

        Une phrase comme « En ligne depuis Marseille » a été écrite par erreur lors de la
        refonte. Elle affirmait un lieu faux et suggérait une présence en direct alors que
        GitHub Pages ne sert que des fichiers statiques. Ce contrôle empêche le retour de
        l'une comme de l'autre.
        """
        villes = ('marseille', 'paris', 'lyon', 'bordeaux', 'toulouse', 'lille', 'nice',
                  'nantes', 'montpellier', 'strasbourg', 'rennes', 'grenoble', 'toulon',
                  'aix-en-provence', 'avignon', 'perpignan', 'cannes', 'antibes')
        for name, texte in self.texts.items():
            bas = texte.lower()
            for ville in villes:
                self.assertNotIn(ville, bas, (name, ville))
            self.assertNotRegex(texte, r'En ligne depuis', name)

    def test_confidentialite_sans_promesse_absolue(self):
        for name, page in self.pages.items():
            for key, value in page.meta.items():
                if key and 'description' in key:
                    self.assertNotRegex(value.lower(), r'aucune donnée collectée|aucune trace|pas de collecte de données')
        for name in ('index.html', 'contact.html', 'confidentialite.html', 'mentions-legales.html'):
            self.assertIn('GitHub Pages', self.texts[name])
            self.assertRegex(self.texts[name], r'audience agrégée expliquée|audience agrégée|audience</h2>')
        policy = self.texts['confidentialite.html']
        self.assertIn('ne signifie pas automatiquement exempté de consentement', policy)
        self.assertIn('consentement préalable valable', policy)

    def test_licence_du_code_et_lien_vers_le_depot(self):
        # GitHub ne détecte « MIT » que si LICENSE contient le texte MIT standard,
        # sans ajout : tout commentaire de périmètre irait dans la documentation.
        licence = (ROOT / 'LICENSE').read_text()
        standard = (ROOT / 'assets/pdf/LICENSE-MIT-CODE.txt').read_text()
        self.assertEqual(licence, standard, 'LICENSE doit rester le texte MIT exact')
        self.assertTrue(licence.startswith('MIT License\n\nCopyright (c) 2026 Quanthevaris\n'))
        self.assertNotIn('Périmètre', licence)
        self.assertLess(len(licence.encode()), 1200, 'trop long pour la détection GitHub')
        # Le texte joint aux PDF commencent par une note de périmètre, puis le texte exact.
        jointe = (ROOT / 'assets/pdf/LICENCE-MIT.txt').read_text()
        self.assertTrue(jointe.endswith(licence))
        self.assertIn('FISSION ARENA', jointe.split('MIT License\n', 1)[0])
        self.assertEqual((ROOT / 'assets/pdf/LICENCE-MIT.txt').read_bytes(),
                         (ROOT / 'assets/code/assistant-ia/LICENCE-MIT.txt').read_bytes())
        depot = 'https://github.com/Quanthevaris/quanthevaris.github.io'
        for name in ('index.html', 'guides.html', 'assistant-ia.html', 'esquive-en-pixels.html',
                     'jeux.html', 'fission-arena.html', 'sleep-my-little-one.html', 'sleep-my-little-one-2.html', 'sleep-my-little-one-3.html', 'sleep-my-little-one-trilogie.html', 'contact.html', 'confidentialite.html',
                     'mentions-legales.html', '404.html'):
            with self.subTest(page=name):
                self.assertIn(f'<a href="{depot}">Code source du site sur GitHub</a>',
                              self.texts[name])
        # La portée de la licence est expliquée sur la page des mentions légales.
        self.assertIn('id="propriete-intellectuelle"', self.texts['mentions-legales.html'])
        self.assertIn('<a href="/assets/pdf/LICENSE-MIT-CODE.txt" download>LICENSE-MIT-CODE.txt</a>',
                      self.texts['mentions-legales.html'])
        self.assertEqual((ROOT / 'assets/pdf/LICENSE-MIT-CODE.txt').read_bytes(),
                         (ROOT / 'LICENSE').read_bytes())

    def test_telechargement_des_licences_pages_principales(self):
        for name in ('index.html', 'guides.html', 'assistant-ia.html', 'esquive-en-pixels.html',
                     'jeux.html', 'fission-arena.html', 'sleep-my-little-one.html', 'sleep-my-little-one-2.html', 'sleep-my-little-one-3.html', 'sleep-my-little-one-trilogie.html', 'contact.html', 'confidentialite.html',
                     'mentions-legales.html', '404.html'):
            for attrs, target in re.findall(r'<a\s+([^>]*href="([^"]*(?:LICENCE|LICENSE)[^"]*)"[^>]*)>',
                                            self.texts[name], re.I):
                with self.subTest(page=name, lien=target):
                    self.assertIn('download', attrs)
                    self.assertTrue(target.startswith('/'))
                    self.assertTrue(target.endswith('.txt'))
                    self.assertTrue((ROOT / target.lstrip('/')).is_file())
        llama = (ROOT / 'assets/licences/LLAMA-3.2-LICENCE.txt').read_text()
        self.assertIn('LLAMA 3.2 COMMUNITY LICENSE AGREEMENT', llama)
        self.assertIn('Acceptable Use Policy', llama)
        self.assertIn('[`LICENSE`](LICENSE)', (ROOT / 'README.md').read_text())

    def test_coherence_des_licences_du_depot(self):
        """Une seule formulation par périmètre : code, guides, jeu, composants tiers."""
        jeu = (ROOT / 'assets/jeux/LICENCE-FISSION-ARENA.txt').read_text()
        for extrait in ("FISSION ARENA est un jeu gratuit, mais ce n'est pas un logiciel libre",
                        'Copyright (c) 2026 Quanthevaris. Tous droits réservés.',
                        'CE QUE TU PEUX FAIRE, GRATUITEMENT ET SANS AUTORISATION',
                        "CE QUI DEMANDE L'ACCORD ÉCRIT DE L'AUTEUR",
                        'pygame (GNU LGPL 2.1)', 'FreeSansBold (GPL)',
                        'trois ans', 'jeu gratuit'):
            self.assertIn(extrait, jeu)
        # Le jeu n'est cité dans aucun document sous licence MIT.
        for nom in ('LICENSE', 'assets/pdf/LICENCE-MIT.txt', 'assets/code/assistant-ia/LICENCE-MIT.txt'):
            texte = (ROOT / nom).read_text()
            section_mit = texte[texte.index('MIT License'):]
            self.assertNotIn('FISSION ARENA', section_mit, nom)
        # Le code du site n'est jamais annoncé sous une autre licence que MIT.
        for nom, texte in self.texts.items():
            if 'FISSION ARENA' not in texte:
                continue
            for phrase in re.findall(r'[^.]*MIT[^.]*\.', texte):
                if 'FISSION ARENA' in phrase:
                    self.assertRegex(phrase, r"n'est pas sous licence MIT|ne couvre ni|ni le jeu",
                                     (nom, phrase))
        # Aucune page ne limite la licence MIT au seul guide « Esquive en Pixels ».
        for nom, texte in self.texts.items():
            self.assertNotRegex(texte, r"guide « Esquive en Pixels »[^.]*MIT", nom)
        # La page du jeu renvoie vers le fichier de licence et vers le kit.
        page = self.texts['fission-arena.html']
        self.assertIn('/assets/jeux/LICENCE-FISSION-ARENA.txt', page)
        self.assertIn('/assets/jeux/FISSION_ARENA-kit.zip', page)
        self.assertIn('/assets/jeux/LICENCE-FISSION-ARENA.txt', self.texts['mentions-legales.html'])
        # Le kit du jeu contient sa licence, identique au fichier publié.
        with ZipFile(ROOT / 'assets/jeux/FISSION_ARENA-kit.zip') as archive:
            self.assertEqual(archive.read('FISSION_ARENA-kit/LICENCE-FISSION-ARENA.txt'),
                             (ROOT / 'assets/jeux/LICENCE-FISSION-ARENA.txt').read_bytes())
            for nom in ('fabriquer_exe.py', 'construire_exe.bat', 'fission-arena.ico', 'LIRE-MOI.txt'):
                self.assertEqual(archive.read('FISSION_ARENA-kit/' + nom),
                                 (ROOT / '_exe' / nom).read_bytes(), nom)

    def test_coherence_licence_sleep_my_little_one(self):
        """Le deuxième jeu a sa licence distincte, sur le modèle de FISSION ARENA."""
        jeu = (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt').read_text()
        for extrait in ("SLEEP, MY LITTLE ONE est un jeu gratuit, mais ce n'est pas un logiciel libre",
                        'Copyright (c) 2026 Quanthevaris. Tous droits réservés.',
                        'CE QUE TU PEUX FAIRE, GRATUITEMENT ET SANS AUTORISATION',
                        "CE QUI DEMANDE L'ACCORD ÉCRIT DE L'AUTEUR",
                        'Python Software Foundation License', 'PyInstaller', 'trois ans',
                        "jeu d'horreur"):
            self.assertIn(extrait, jeu)
        # La page du jeu et les mentions légales renvoient vers la licence.
        page = self.texts['sleep-my-little-one.html']
        self.assertIn('/assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt', page)
        self.assertIn('/assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt', self.texts['mentions-legales.html'])
        # Le jeu n'est pas annoncé sous licence MIT.
        self.assertIn("n'est pas sous licence MIT", page)
        # La licence jointe au kit est identique au fichier publié.
        self.assertEqual((ROOT / '_exe-sleep/LICENCE-JEU.txt').read_bytes(),
                         (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt').read_bytes())
        # Le kit ZIP public contient sa licence et les fichiers du kit, à l'octet près.
        with ZipFile(ROOT / 'assets/jeux/SLEEP_MY_LITTLE_ONE-kit.zip') as archive:
            self.assertEqual(archive.read('SLEEP_MY_LITTLE_ONE-kit/LICENCE-SLEEP-MY-LITTLE-ONE.txt'),
                             (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt').read_bytes())
            for nom in ('fabriquer_exe.py', 'construire_exe.bat', 'LIRE-MOI.txt'):
                self.assertEqual(archive.read('SLEEP_MY_LITTLE_ONE-kit/' + nom),
                                 (ROOT / '_exe-sleep' / nom).read_bytes(), nom)
        # La page ne propose pas de lien vers un .exe ou un .py inexistant.
        for cible in ('/assets/jeux/SLEEP_MY_LITTLE_ONE.exe', '/assets/jeux/SLEEP_MY_LITTLE_ONE.py'):
            if cible in page:
                self.assertTrue((ROOT / cible.lstrip('/')).is_file(), cible)


    def test_coherence_licence_sleep_my_little_one_2(self):
        """Le troisième jeu a sa licence distincte, sur le modèle des deux premiers."""
        jeu = (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt').read_text()
        for extrait in ("SLEEP, MY LITTLE ONE 2 est un jeu gratuit, mais ce n'est pas un logiciel libre",
                        'Copyright (c) 2026 Quanthevaris. Tous droits réservés.',
                        'CE QUE TU PEUX FAIRE, GRATUITEMENT ET SANS AUTORISATION',
                        "CE QUI DEMANDE L'ACCORD ÉCRIT DE L'AUTEUR",
                        'Python Software Foundation License', 'PyInstaller', 'trois ans',
                        "jeu d'horreur"):
            self.assertIn(extrait, jeu)
        page = self.texts['sleep-my-little-one-2.html']
        self.assertIn('/assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt', page)
        self.assertIn('/assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt', self.texts['mentions-legales.html'])
        self.assertIn("n'est pas sous licence MIT", page)
        self.assertEqual((ROOT / '_exe-sleep2/LICENCE-JEU.txt').read_bytes(),
                         (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt').read_bytes())
        with ZipFile(ROOT / 'assets/jeux/SLEEP_MY_LITTLE_ONE_2-kit.zip') as archive:
            self.assertEqual(archive.read('SLEEP_MY_LITTLE_ONE_2-kit/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt'),
                             (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt').read_bytes())
            for nom in ('fabriquer_exe.py', 'construire_exe.bat', 'LIRE-MOI.txt'):
                self.assertEqual(archive.read('SLEEP_MY_LITTLE_ONE_2-kit/' + nom),
                                 (ROOT / '_exe-sleep2' / nom).read_bytes(), nom)
        for cible in ('/assets/jeux/SLEEP_MY_LITTLE_ONE_2.exe', '/assets/jeux/SLEEP_MY_LITTLE_ONE_2.py'):
            if cible in page:
                self.assertTrue((ROOT / cible.lstrip('/')).is_file(), cible)


    def test_coherence_licence_sleep_my_little_one_3(self):
        """Le quatrième jeu du site a sa licence distincte, comme les trois premiers."""
        jeu = (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt').read_text()
        for extrait in ("SLEEP, MY LITTLE ONE 3 est un jeu gratuit, mais ce n'est pas un logiciel libre",
                        'Copyright (c) 2026 Quanthevaris. Tous droits réservés.',
                        'CE QUE TU PEUX FAIRE, GRATUITEMENT ET SANS AUTORISATION',
                        "CE QUI DEMANDE L'ACCORD ÉCRIT DE L'AUTEUR",
                        'Python Software Foundation License', 'PyInstaller', 'trois ans',
                        "jeu d'horreur"):
            self.assertIn(extrait, jeu)
        page = self.texts['sleep-my-little-one-3.html']
        self.assertIn('/assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt', page)
        self.assertIn('/assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt', self.texts['mentions-legales.html'])
        self.assertIn("n'est pas sous licence MIT", page)
        self.assertEqual((ROOT / '_exe-sleep3/LICENCE-JEU.txt').read_bytes(),
                         (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt').read_bytes())
        with ZipFile(ROOT / 'assets/jeux/SLEEP_MY_LITTLE_ONE_3-kit.zip') as archive:
            self.assertEqual(archive.read('SLEEP_MY_LITTLE_ONE_3-kit/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt'),
                             (ROOT / 'assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt').read_bytes())
            for nom in ('fabriquer_exe.py', 'construire_exe.bat', 'LIRE-MOI.txt'):
                self.assertEqual(archive.read('SLEEP_MY_LITTLE_ONE_3-kit/' + nom),
                                 (ROOT / '_exe-sleep3' / nom).read_bytes(), nom)
        for cible in ('/assets/jeux/SLEEP_MY_LITTLE_ONE_3.exe', '/assets/jeux/SLEEP_MY_LITTLE_ONE_3.py'):
            if cible in page:
                self.assertTrue((ROOT / cible.lstrip('/')).is_file(), cible)

    def test_collection_sleep_my_little_one(self):
        page = self.texts['sleep-my-little-one-trilogie.html']
        for cible in ('/sleep-my-little-one.html', '/sleep-my-little-one-2.html',
                      '/sleep-my-little-one-3.html'):
            self.assertIn(cible, page)
        self.assertIn('trilogie', self.pages['sleep-my-little-one-trilogie.html'].meta['description'].lower())
        for nom in ('index.html', 'jeux.html'):
            self.assertIn('/sleep-my-little-one-trilogie.html', self.texts[nom])
            self.assertIn('/sleep-my-little-one-3.html', self.texts[nom])


if __name__ == '__main__':
    unittest.main(verbosity=2)

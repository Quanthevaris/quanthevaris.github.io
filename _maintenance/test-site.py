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


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.meta = {}
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        for key in ('href', 'src'):
            if key in attrs:
                self.links.append(attrs[key])
        if 'srcset' in attrs:
            self.links.extend(item.strip().split()[0] for item in attrs['srcset'].split(','))
        if tag == 'meta':
            self.meta[attrs.get('name', attrs.get('property'))] = attrs.get('content', '')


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

    def test_accueil_editorial_et_art_direction(self):
        """L'accueil reprend l'habillage d'avant sur le contenu d'aujourd'hui."""
        text = self.texts['index.html']
        hero = text.split('<section class="hero hero-editorial">', 1)[1].split('</section>', 1)[0]
        self.assertIn('class="hero-title"', hero)
        # L'illustration d'ambiance d'origine est de retour.
        self.assertIn('/assets/img/code-to-play-hero', hero)
        self.assertIn('class="hero-artwork"', hero)
        # Aucun jeu ni guide n'est mis en avant sur l'accueil : le héros mène aux
        # deux catalogues, pas à un titre précis, et aucune section « à la une »
        # ne hisse une entrée au-dessus des autres.
        self.assertNotRegex(hero, r'href="/(mirroryn|fission-arena|sleep-my-little-one|esquive-en-pixels|dans-le-viseur|assistant-ia|guide-assistant-ia)\.html')
        self.assertNotIn('À la une', text)
        self.assertNotIn('log-link', text)
        self.assertIn('/assets/img/esquive-preview.png', text)
        # Le héros annonce les vrais chiffres et les deux familles de contenus.
        self.assertIn('<span>5 jeux à télécharger</span>', hero)
        self.assertIn('<span>4 guides</span>', hero)
        for cible in ('/jeux.html', '/guides.html', '/carnet.html', '/contact.html'):
            self.assertIn(cible, text)

    def test_accueil_distingue_les_deux_pdf(self):
        version = json.loads((ROOT / 'assets/pdf/assistant-ia-version.json').read_text())
        text = self.texts['index.html']
        hero = text.split('<section class="hero hero-editorial">', 1)[1].split('</section>', 1)[0]
        self.assertNotIn('PDF de 25 pages', hero)
        self.assertIn(f'PDF IA : <span data-ia-pages>{version["pages"]}</span> pages', text)
        self.assertIn('Code des guides sous licence MIT', text)

    def test_pages_editoriales_nouvelles(self):
        """Les pages restantes sont complètes ; les pages retirées le sont vraiment."""
        for nom in ('carnet.html', 'index.html', 'jeux.html', 'guides.html'):
            with self.subTest(page=nom):
                page = self.pages[nom]
                self.assertIn('description', page.meta)
                self.assertTrue(page.meta['description'].strip())
                self.assertIn('og:image', page.meta)
                self.assertIn('canonical', self.texts[nom])
        # Retour à l'apparence et au périmètre d'avant : ces pages ont disparu.
        for nom in ('mirroryn.html', 'dans-le-viseur.html', 'atelier.html',
                    'carnet/mirroryn-cellule-01.html', 'carnet/dans-le-viseur-20-etapes.html',
                    'carnet/publier-un-executable.html'):
            with self.subTest(page=nom):
                self.assertFalse((ROOT / nom).exists(), nom)
        # Aucun fichier ne doit plus renvoyer vers elles.
        for nom, texte in self.texts.items():
            for chemin in ('mirroryn.html', 'dans-le-viseur.html', 'atelier.html',
                           'carnet/mirroryn-cellule-01.html', 'carnet/dans-le-viseur-20-etapes.html',
                           'carnet/publier-un-executable.html'):
                with self.subTest(page=nom, lien=chemin):
                    self.assertNotIn(href := f'"{chemin}"', texte, nom)

    def test_catalogue_jeux_et_accueil_derivent_la_meme_liste(self):
        """L'accueil ne doit pas gonfler son catalogue avec des guides."""
        jeux = self.texts['jeux.html']
        accueil = self.texts['index.html']
        # Le catalogue porte les titres affichés, dans les entrées filtrables.
        titres_jeux = re.findall(r'<h2 class="entry-title">(?:<a[^>]*>)?([^<]+)', jeux)
        self.assertEqual(len(titres_jeux), 5, titres_jeux)
        # Sur l'accueil, le bloc « Les jeux » liste exactement les mêmes titres.
        bloc = accueil.split('Cinq jeux à télécharger', 1)[1].split('</section>', 1)[0]
        titres_accueil = re.findall(r'<h3 class="log-title">(?:<a[^>]*>)?([^<]+)', bloc)
        self.assertEqual(len(titres_accueil), 5, titres_accueil)
        self.assertEqual(sorted(x.strip() for x in titres_accueil),
                         sorted(x.strip() for x in titres_jeux),
                         (titres_accueil, titres_jeux))

    def test_telechargement_accessible_depuis_le_catalogue(self):
        """Chaque jeu du catalogue offre un téléchargement qui correspond à un fichier."""
        jeux = self.texts['jeux.html']
        self.assertEqual(jeux.count('class="entry-dl"'), 5)
        for lien in re.findall(r'href="(/assets/jeux/[^"]*-kit\.zip)"', jeux):
            with self.subTest(lien=lien):
                self.assertTrue((ROOT / lien.lstrip('/')).is_file(), lien)
        # MIRRORYN est servi depuis le site, comme les autres jeux.
        for archive in ('MIRRORYN_Windows64.zip', 'MIRRORYN_Linux64.zip'):
            self.assertIn(f'/assets/jeux/{archive}', jeux)
            self.assertTrue((ROOT / 'assets/jeux' / archive).is_file(), archive)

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
        self.assertIn('Python et Ollama', titre)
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
                     'mentions-legales.html', '404.html', 'carnet.html'):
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
                     'mentions-legales.html', '404.html', 'carnet.html'):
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

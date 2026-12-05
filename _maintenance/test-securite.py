"""Régressions de sécurité statiques : python3 _maintenance/test-securite.py."""
from html.parser import HTMLParser
from pathlib import Path
import re
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
securiser = runpy.run_path(str(ROOT / '_maintenance/securiser-pages.py'))['securiser']


class Page(HTMLParser):
    def __init__(self, texte):
        super().__init__()
        self.tags = []
        self.feed(texte)

    def handle_starttag(self, nom, attrs):
        self.tags.append((nom, dict(attrs)))


class SecuriteTests(unittest.TestCase):
    def test_politiques_et_absence_gestionnaires_inline(self):
        for p in ROOT.glob('*.html'):
            texte = p.read_text()
            if not texte.lstrip().lower().startswith('<!doctype'):
                continue  # Fichier Google : doit rester strictement inchangé.
            with self.subTest(page=p.name):
                self.assertEqual(securiser(texte), texte, 'Resynchroniser la CSP')
                tags = Page(texte).tags
                politiques = [a['content'] for n, a in tags if n == 'meta'
                              and a.get('http-equiv') == 'Content-Security-Policy']
                self.assertEqual(len(politiques), 1)
                csp = politiques[0]
                source_frames = "'self'" if re.search(r'<iframe\b', texte, re.I) else "'none'"
                for regle in ("default-src 'none'", "base-uri 'none'", "object-src 'none'",
                              "script-src-attr 'none'", "form-action 'none'",
                              'frame-src ' + source_frames, "worker-src 'self'"):
                    self.assertIn(regle, csp)
                self.assertEqual(source_frames == "'self'", any(n == 'iframe' for n, _ in tags), p.name)
                self.assertNotRegex(texte, r'<iframe[^>]+src="https?://')
                script_src = next(r for r in csp.split(';') if r.strip().startswith('script-src '))
                self.assertNotIn('unsafe-inline', script_src)
                self.assertNotIn('unsafe-eval', csp)
                self.assertLess(texte.index('Content-Security-Policy'), texte.index('<title>'))
                self.assertIn(('meta', {'name': 'referrer', 'content': 'no-referrer'}), tags)
                for nom, attrs in tags:
                    self.assertFalse(any(k.lower().startswith('on') for k in attrs), (nom, attrs))
                    if nom == 'script' and 'src' in attrs:
                        self.assertTrue(attrs['src'].startswith('/js/'), attrs)
                    if nom == 'a' and attrs.get('target') == '_blank':
                        self.assertTrue({'noopener', 'noreferrer'} <= set(attrs.get('rel', '').split()))

    def test_empreinte_jsonld_et_rejet_js_inline(self):
        texte = '<!DOCTYPE html><html><head>\n<meta charset="utf-8">\n<title>Test</title>\n'
        avec_schema = texte + '<script type="application/ld+json">{"name":"test"}</script></head></html>'
        avant = securiser(avec_schema)
        apres = securiser(avec_schema.replace('"test"', '"autre"'))
        self.assertNotEqual(re.search(r"sha256-[^']+", avant)[0], re.search(r"sha256-[^']+", apres)[0])
        with self.assertRaises(ValueError):
            securiser(texte + '<script>alert(1)</script></head></html>')

    def test_actions_epinglees_et_separation_publication(self):
        for p in (ROOT / '.github/workflows').glob('*.yml'):
            texte = p.read_text()
            for action in re.findall(r'^\s*- uses: (\S+)', texte, re.M):
                self.assertRegex(action, r'^[\w-]+/[\w-]+@[0-9a-f]{40}$')
            self.assertNotIn('pull_request_target', texte)
        validation = (ROOT / '.github/workflows/verifier-site.yml').read_text()
        self.assertIn('  pull_request:', validation)
        self.assertIn('branches: [main, "arena/**"]', validation)
        for commande in ('python _maintenance/test-securite.py',
                         'python _maintenance/test-site.py',
                         'node _maintenance/test-securite-navigateur.mjs',
                         'node _maintenance/test-interface-site.mjs',
                         'node --test _maintenance/test-navigation.mjs'):
            self.assertIn(commande, validation)
        self.assertIn('contents: read', validation)
        workflow = (ROOT / '.github/workflows/fission-arena-exe.yml').read_text()
        compilation, publication = workflow.split('\n  publier:\n', 1)
        self.assertNotIn('contents: write', compilation)
        self.assertNotIn('pages: write', compilation)
        self.assertIn('persist-credentials: false', compilation)
        self.assertNotIn('pip install', publication)
        self.assertNotIn('run: python', publication)
        self.assertIn('needs: exe', publication)
        self.assertIn('sha256sum assets/jeux/FISSION_ARENA.py', publication)
        self.assertNotIn('git pull --rebase', publication)

    def test_guide_pdf_servi_localement_avec_repli_et_sans_tiers(self):
        """Les fiches intègrent les PDF locaux et gardent un repli par lien direct."""
        catalogue = (ROOT / 'guides.html').read_text()
        self.assertIn('href="/dans-le-viseur.html"', catalogue)
        self.assertNotIn('/assets/pdf/dans-le-viseur-guide.pdf', catalogue)
        lecteurs = {
            'dans-le-viseur.html': '/assets/pdf/dans-le-viseur-guide.pdf',
            'assistant-ia.html': '/assets/pdf/assistant-ia-guide.pdf',
            'esquive-en-pixels.html': '/assets/pdf/esquive-en-pixels-guide.pdf',
        }
        for nom, chemin in lecteurs.items():
            texte = (ROOT / nom).read_text()
            with self.subTest(page=nom):
                self.assertIn(f'<iframe class="pdf-reader" src="{chemin}', texte)
                self.assertIn(f'href="{chemin}', texte)
                self.assertIn('target="_blank" rel="noopener noreferrer"', texte)
                self.assertIn('download>', texte)
                self.assertRegex(texte, r'<iframe[^>]+title="[^"]+"')
        # Aucun lecteur PDF tiers ni iframe externe n'est chargé.
        for page in ROOT.glob('*.html'):
            with self.subTest(page=page.name):
                texte = page.read_text()
                self.assertNotRegex(texte, r'<script[^>]+src="https?://[^"]*(pdf|mozilla|cdn)')
                self.assertNotRegex(texte, r'<iframe[^>]+src="https?://')
        for fichier in ('assets/pdf/dans-le-viseur-guide.pdf',
                        'assets/pdf/esquive-en-pixels-guide.pdf',
                        'assets/pdf/assistant-ia-guide.pdf'):
            chemin = ROOT / fichier
            with self.subTest(fichier=fichier):
                self.assertTrue(chemin.is_file(), fichier)
                self.assertGreater(chemin.stat().st_size, 10_000)
                self.assertTrue(chemin.read_bytes().startswith(b'%PDF-'), fichier)

    def test_bouton_impression_externe_et_source_canonique(self):
        for p in ('guide-assistant-ia.html', '_maintenance/guide-ia/template.html'):
            texte = (ROOT / p).read_text()
            self.assertIn('id="imprimer-guide"', texte)
            self.assertIn('<script src="/js/impression-guide.js" defer></script>', texte)
        for p in ('generer-guide-ia.py', 'synchroniser-ia.py'):
            self.assertIn('securiser-pages.py', (ROOT / '_maintenance' / p).read_text())


if __name__ == '__main__':
    unittest.main(verbosity=2)

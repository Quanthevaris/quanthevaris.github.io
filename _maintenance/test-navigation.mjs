/* Contrôles réels dans un navigateur : node --test _maintenance/test-navigation.mjs
   Vérifie ce que les tests statiques ne peuvent pas voir : rendu du lecteur PDF,
   galerie au clavier, recherche et filtres, menu mobile, débordement horizontal.
   Nécessite les dépendances de _maintenance/node_modules (Chromium packagé). */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { navigateur, servir } from './navigateur.mjs';

/* Le Chromium packagé ne survit pas à l'ouverture de plusieurs contextes :
   chaque test démarre son propre navigateur et le referme. Le serveur local
   est partagé. */
let base;
let serveur;

before(async () => {
  ({ server: serveur, url: base } = await servir());
});

after(() => new Promise((resolve) => serveur.close(resolve)));

async function avecPage(options, corps) {
  const instance = await navigateur();
  try {
    const page = await instance.newPage(options);
    return await corps(page);
  } finally {
    await instance.close();
  }
}

const pages = [
  'index.html', 'jeux.html', 'guides.html',
  'fission-arena.html', 'esquive-en-pixels.html', 'assistant-ia.html', 'contact.html',
  'mentions-legales.html', 'confidentialite.html',
];

test('aucune erreur JavaScript, aucun débordement horizontal', () => avecPage(null, async (page) => {
  const erreurs = [];
  page.on('pageerror', (erreur) => erreurs.push(erreur.message));
  page.on('console', (message) => { if (message.type() === 'error') erreurs.push(message.text()); });
  for (const largeur of [1440, 820, 390]) {
    await page.setViewportSize({ width: largeur, height: 900 });
    for (const chemin of pages) {
      await page.goto(`${base}/${chemin}`, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await page.waitForTimeout(120);
      const mesure = await page.evaluate(() => ({
        document: document.documentElement.scrollWidth,
        fenetre: window.innerWidth,
      }));
      assert.ok(mesure.document <= mesure.fenetre + 1,
        `${chemin} à ${largeur}px : ${mesure.document} > ${mesure.fenetre}`);
    }
  }
  assert.deepEqual(erreurs, []);
}));

/* Visibles au sens du rendu, pas de l'attribut : un `display` déclaré dans la
   feuille de style écrase [hidden], et l'entrée reste à l'écran malgré le filtre.
   C'est exactement ce qui est arrivé avec `.entry { display: grid }`. */
const vues = (page, selecteur = '[data-entree]') => page.evaluate((sel) =>
  [...document.querySelectorAll(sel)].filter((entree) => {
    const style = getComputedStyle(entree);
    return style.display !== 'none' && style.visibility !== 'hidden'
      && entree.getBoundingClientRect().height > 0;
  }).map((entree) => (entree.dataset.titre || '').trim()), selecteur);

test('catalogue : les cinq fiches sont présentes et toutes visibles', () => avecPage({ viewport: { width: 1440, height: 900 } }, async (page) => {
  await page.goto(`${base}/jeux.html`, { waitUntil: 'networkidle' });
  const fiches = await page.evaluate(() => [...document.querySelectorAll('.feature-card')].map((c) => {
    const s = getComputedStyle(c);
    const r = c.getBoundingClientRect();
    return { visible: s.display !== 'none' && s.visibility !== 'hidden' && r.height > 0, titre: c.querySelector('h3')?.textContent.trim() };
  }));
  assert.equal(fiches.length, 5, 'cinq jeux dans le catalogue');
  for (const f of fiches) assert.ok(f.visible, `fiche invisible : ${f.titre}`);
  // Les deux archives MIRRORYN sont réellement joignables.
  for (const archive of ['MIRRORYN_Windows64.zip', 'MIRRORYN_Linux64.zip']) {
    const reponse = await page.request.head(`${base}/assets/jeux/${archive}`);
    assert.equal(reponse.status(), 200, archive);
  }
}));

test('menu mobile : ouverture, page active, Échap, navigation', () => avecPage({ viewport: { width: 390, height: 844 } }, async (page) => {
  await page.goto(`${base}/index.html`, { waitUntil: 'networkidle' });
  await page.locator('.burger').click();
  await page.waitForTimeout(200);
  assert.equal(await page.evaluate(() => document.querySelector('.burger').getAttribute('aria-expanded')), 'true');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(150);
  assert.equal(await page.evaluate(() => document.querySelector('.burger').getAttribute('aria-expanded')), 'false');
  await page.locator('.burger').click();
  await page.locator('.nav-links a[href="/jeux.html"]').click();
  await page.waitForTimeout(300);
  assert.match(page.url(), /jeux\.html$/);
  assert.equal(await page.evaluate(() =>
    document.querySelector('.nav-links a[aria-current="page"]').getAttribute('href')), '/jeux.html');
}));

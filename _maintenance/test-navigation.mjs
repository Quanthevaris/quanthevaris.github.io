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
  'index.html', 'jeux.html', 'guides.html', 'mirroryn.html', 'dans-le-viseur.html',
  'carnet.html', 'carnet/mirroryn-cellule-01.html', 'atelier.html',
  'fission-arena.html', 'esquive-en-pixels.html', 'assistant-ia.html', 'contact.html',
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

test('galerie : ouverture, flèches, Échap, focus rendu', () => avecPage({ viewport: { width: 1440, height: 900 } }, async (page) => {
  await page.goto(`${base}/mirroryn.html`, { waitUntil: 'networkidle' });
  await page.locator('.gallery .shot').first().click();
  const premiere = await page.evaluate(() => document.querySelector('.lightbox img').getAttribute('src'));
  assert.match(premiere, /mirroryn-cellule\.jpg$/);
  await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(150);
  const deuxieme = await page.evaluate(() => document.querySelector('.lightbox img').getAttribute('src'));
  assert.notEqual(premiere, deuxieme);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(150);
  assert.equal(await page.evaluate(() => document.querySelector('.lightbox').hidden), true);
  assert.equal(await page.evaluate(() => document.activeElement.classList.contains('shot')), true);
}));

/* Visibles au sens du rendu, pas de l'attribut : un `display` déclaré dans la
   feuille de style écrase [hidden], et l'entrée reste à l'écran malgré le filtre.
   C'est exactement ce qui est arrivé avec `.entry { display: grid }`. */
const vues = (page, selecteur = '[data-entree]') => page.evaluate((sel) =>
  [...document.querySelectorAll(sel)]
    .filter((e) => getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0)
    .map((e) => e.dataset.titre), selecteur);

test('catalogue : recherche accentuée, état vide, filtres, URL partageable', () => avecPage({ viewport: { width: 1440, height: 900 } }, async (page) => {
  await page.goto(`${base}/jeux.html`, { waitUntil: 'networkidle' });
  const visibles = () => vues(page);
  assert.equal((await visibles()).length, 5);
  await page.locator('[data-recherche]').fill('horreur');
  await page.waitForTimeout(120);
  assert.equal((await visibles()).length, 3);
  await page.locator('[data-recherche]').fill('arenne');
  await page.waitForTimeout(120);
  assert.equal((await visibles()).length, 0);
  assert.equal(await page.evaluate(() => !document.querySelector('[data-vide]').hidden), true);
  await page.locator('[data-reinitialiser]').click();
  await page.waitForTimeout(120);
  assert.equal((await visibles()).length, 5);
  await page.locator('[data-filtre-plateforme="linux"]').click();
  await page.waitForTimeout(120);
  assert.deepEqual(await visibles(), ['MIRRORYN']);
  assert.match(await page.evaluate(() => location.search), /plateforme=linux/);
  await page.goto(`${base}/jeux.html?q=fission`, { waitUntil: 'networkidle' });
  const depuisUrl = await vues(page);
  assert.deepEqual(depuisUrl, ['FISSION ARENA']);
}));

test('filtres de niveau des guides : le rendu suit vraiment le filtre', () => avecPage({ viewport: { width: 1440, height: 1000 } }, async (page) => {
  await page.goto(`${base}/guides.html`, { waitUntil: 'networkidle' });
  assert.equal((await vues(page)).length, 4, 'les quatre guides sont visibles au départ');

  await page.locator('[data-filtre-type="debutant"]').click();
  await page.waitForTimeout(150);
  assert.deepEqual(await vues(page), ['Esquive en Pixels'], 'seul le guide débutant doit rester à l’écran');
  assert.match(await page.evaluate(() => document.querySelector('[data-compteur]').textContent), /^1 sur 4/);

  await page.locator('[data-filtre-type="intermediaire"]').click();
  await page.waitForTimeout(150);
  assert.equal((await vues(page)).length, 3, 'trois guides intermédiaires');
  assert.ok(!(await vues(page)).includes('Esquive en Pixels'));

  await page.locator('[data-filtre-type="tout"]').click();
  await page.waitForTimeout(150);
  assert.equal((await vues(page)).length, 4);

  // Le niveau doit être lisible sur chaque ligne, sinon le filtre reste invérifiable.
  const lignes = await page.evaluate(() => [...document.querySelectorAll('[data-entree]')].map((e) => ({
    badge: e.querySelector('.tag').textContent,
    meta: e.querySelector('.entry-meta').textContent,
  })));
  for (const { badge, meta } of lignes) {
    assert.match(badge, /débutant|intermédiaire/, badge);
    // Pas de doublon du niveau entre le badge et la mention voisine.
    const niveaux = (meta.match(/débutant|intermédiaire/g) || []).length;
    assert.equal(niveaux, 1, meta.trim());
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
  await page.locator('.nav-links a[href="/carnet.html"]').click();
  await page.waitForTimeout(300);
  assert.match(page.url(), /carnet\.html$/);
  assert.equal(await page.evaluate(() =>
    document.querySelector('.nav-links a[aria-current="page"]').getAttribute('href')), '/carnet.html');
}));

test('lecteur PDF : première page rendue, vignettes, navigation', () => avecPage({ viewport: { width: 1440, height: 1000 } }, async (page) => {
  await page.goto(`${base}/dans-le-viseur.html`, { waitUntil: 'networkidle' });
  await page.locator('[data-lecteur]').scrollIntoViewIfNeeded();
  await page.waitForFunction(() => {
    const texte = document.querySelector('[data-statut]')?.textContent || '';
    return /Page \d+ sur 80/.test(texte);
  }, { timeout: 60000 });
  const rendu = await page.evaluate(() => {
    const canvas = document.getElementById('pdf-canvas');
    return { largeur: canvas.width, hauteur: canvas.height };
  });
  assert.ok(rendu.largeur > 400 && rendu.hauteur > 400, JSON.stringify(rendu));
  await page.waitForFunction(() =>
    document.querySelectorAll('[data-vignettes] .thumb').length >= 20, { timeout: 60000 });
  const empreinte = () => page.evaluate(() => {
    const canvas = document.getElementById('pdf-canvas');
    const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
    let somme = 0;
    for (let i = 0; i < pixels.length; i += 997) somme = (somme * 31 + pixels[i]) >>> 0;
    return somme;
  });
  const avant = await empreinte();
  await page.locator('[data-page-suivante]').click();
  // Attendre que le canevas change vraiment plutôt qu'une durée fixe : sur une machine
  // lente, 1,2 s ne suffisaient pas et le test échouait une fois sur dix.
  await page.waitForFunction((precedente) => {
    const canvas = document.getElementById('pdf-canvas');
    if (!canvas || canvas.width === 0) return false;
    const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
    let somme = 0;
    for (let i = 0; i < pixels.length; i += 997) somme = (somme * 31 + pixels[i]) >>> 0;
    return somme !== precedente;
  }, avant, { timeout: 30000 });
  assert.notEqual(await empreinte(), avant, 'la page 2 doit être différente de la page 1');
}));

/* Contrôles réels dans un navigateur : node --test _maintenance/test-navigation.mjs
   Vérifie le rendu responsive des pages, les cartes des catalogues, les liens de
   détail, le menu mobile et l'absence d'erreur JavaScript.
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
  'mirroryn.html', 'dans-le-viseur.html', 'guide-assistant-ia.html', 'fission-arena.html',
  'esquive-en-pixels.html', 'assistant-ia.html', 'contact.html',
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

test('catalogue : les cinq fiches sont présentes et toutes visibles', () => avecPage({ viewport: { width: 1440, height: 900 } }, async (page) => {
  await page.goto(`${base}/jeux.html`, { waitUntil: 'networkidle' });
  const fiches = await page.evaluate(() => [...document.querySelectorAll('.feature-card')].map((c) => {
    const s = getComputedStyle(c);
    const r = c.getBoundingClientRect();
    return { visible: s.display !== 'none' && s.visibility !== 'hidden' && r.height > 0, titre: c.querySelector('h3')?.textContent.trim() };
  }));
  assert.equal(fiches.length, 5, 'cinq jeux dans le catalogue');
  for (const f of fiches) assert.ok(f.visible, `fiche invisible : ${f.titre}`);
  // La carte renvoie à la fiche, puis les deux archives y sont téléchargeables.
  assert.equal(await page.locator('a[href="/mirroryn.html"]').count(), 1);
  await page.goto(`${base}/mirroryn.html`, { waitUntil: 'networkidle' });
  for (const archive of ['MIRRORYN_Windows64.zip', 'MIRRORYN_Linux64.zip']) {
    const lien = page.locator(`a[href="/assets/jeux/${archive}"]`);
    assert.equal(await lien.count(), 2, `${archive} apparaît dans le héros et le CTA final`);
    const reponse = await page.request.head(`${base}/assets/jeux/${archive}`);
    assert.equal(reponse.status(), 200, archive);
  }
}));

test('le guide Dans le viseur ouvre sa fiche avant le PDF et le ZIP', () => avecPage({ viewport: { width: 1280, height: 900 } }, async (page) => {
  await page.goto(`${base}/guides.html`, { waitUntil: 'networkidle' });
  const bouton = page.locator('#viseur a[href="/dans-le-viseur.html"]');
  assert.equal(await bouton.count(), 1);
  assert.match(await bouton.innerText(), /Voir le guide/);
  await page.goto(`${base}/dans-le-viseur.html`, { waitUntil: 'networkidle' });
  const pdf = '/assets/pdf/dans-le-viseur-guide.pdf?v=365e44cc12de';
  const kit = '/assets/code/dans-le-viseur-kit.zip';
  assert.ok(await page.locator(`a[download][href="${pdf}"]`).count() >= 2,
    'le PDF est téléchargeable depuis le héros et le CTA final');
  assert.equal(await page.locator(`a[target="_blank"][href="${pdf}"]`).count(), 1,
    'le lecteur propose aussi un repli d’ouverture dans un nouvel onglet');
  assert.ok(await page.locator(`a[download][href="${kit}"]`).count() >= 2,
    'le kit ZIP est téléchargeable depuis le héros et le CTA final');
  for (const fichier of [pdf, kit]) {
    const reponse = await page.request.head(`${base}${fichier}`);
    assert.equal(reponse.status(), 200, fichier);
  }
}));

test('menu mobile et clavier : lien d’évitement, focus visible, Échap, navigation', () => avecPage({ viewport: { width: 390, height: 844 } }, async (page) => {
  await page.goto(`${base}/index.html`, { waitUntil: 'networkidle' });
  await page.keyboard.press('Tab');
  const focus = await page.evaluate(() => ({
    lien: document.activeElement.classList.contains('skip-link'),
    gauche: getComputedStyle(document.activeElement).left,
    contour: getComputedStyle(document.activeElement).outlineWidth,
  }));
  assert.equal(focus.lien, true, 'le premier arrêt clavier est le lien d’évitement');
  assert.equal(focus.gauche, '0px', 'le lien d’évitement devient visible au focus');
  assert.notEqual(focus.contour, '0px', 'le focus clavier possède un contour visible');
  await page.locator('.burger').focus();
  await page.keyboard.press('Enter');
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

  await page.goto(`${base}/guide-assistant-ia.html`, { waitUntil: 'networkidle' });
  await page.keyboard.press('Tab');
  const guideFocus = await page.evaluate(() => {
    const lien = document.activeElement;
    const rect = lien.getBoundingClientRect();
    return {
      skip: lien.classList.contains('skip-link'),
      visible: rect.left >= 0 && rect.top >= 0 && rect.right <= innerWidth,
      outline: getComputedStyle(lien).outlineWidth,
    };
  });
  assert.equal(guideFocus.skip, true, 'le premier arrêt du guide long est son lien d’évitement');
  assert.equal(guideFocus.visible, true, 'le lien d’évitement devient visible au focus');
  assert.notEqual(guideFocus.outline, '0px', 'le lien d’évitement a un focus visible');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(100);
  assert.ok(page.url().endsWith('/guide-assistant-ia.html#contenu'),
    'le lien d’évitement amène au contenu du guide');
}));

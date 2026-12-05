/* Contrôle du site statique en navigateur, sans envoyer de mesure d’audience. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { navigateur, servir, root } from './navigateur.mjs';

const {server, url} = await servir();
let browser;
try {
  browser = await navigateur();
  const page = await browser.newPage();
  const erreurs = [];
  page.on('pageerror', e => erreurs.push(e.message));
  mkdirSync(resolve(root, '.cache'), {recursive: true});
  const pages = ['index.html', 'guides.html', 'jeux.html', 'mirroryn.html', 'dans-le-viseur.html',
    'assistant-ia.html', 'guide-assistant-ia.html', 'esquive-en-pixels.html', 'fission-arena.html',
    'sleep-my-little-one.html', 'sleep-my-little-one-2.html', 'sleep-my-little-one-3.html',
    'sleep-my-little-one-trilogie.html', 'contact.html', 'mentions-legales.html',
    'confidentialite.html', '404.html'];
  const viewports = [
    {width: 320, height: 720}, {width: 375, height: 812}, {width: 768, height: 1024},
    {width: 1024, height: 768}, {width: 1366, height: 900}, {width: 1920, height: 1080},
    {width: 844, height: 390}, // tablette/mobile en paysage
  ];
  for (const viewport of viewports) {
    await page.setViewportSize(viewport);
    const largeur = viewport.width;
    for (const fichier of pages) {
      const reponse = await page.goto(url + '/' + fichier, {waitUntil: 'networkidle'});
      assert.equal(reponse.status(), 200, fichier);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),
        false, fichier + ' déborde à ' + largeur);
      await page.locator('img').evaluateAll(images => Promise.all(images.map(async image => {
        image.loading = 'eager';
        await image.decode();
      })));
      if (largeur === 375 && fichier === 'assistant-ia.html') {
        await page.screenshot({path: resolve(root, '.cache/relecture-ia-mobile.png'), fullPage: true});
      }
      if (largeur === 1366 && fichier === 'index.html') {
        await page.screenshot({path: resolve(root, '.cache/relecture-accueil.png')});
      }
    }
  }
  await page.emulateMedia({reducedMotion: 'reduce'});
  await page.goto(url + '/index.html', {waitUntil: 'domcontentloaded'});
  const durees = await page.locator('.btn').first().evaluate(element =>
    getComputedStyle(element).transitionDuration.split(',').map(value => parseFloat(value)));
  assert.ok(durees.length && durees.every(value => value <= 0.001),
    'la préférence réduire les animations doit raccourcir les transitions');
  await page.emulateMedia({reducedMotion: 'no-preference'});

  const telechargements = new Set();
  for (const fichier of pages) {
    await page.goto(url + '/' + fichier, {waitUntil: 'domcontentloaded'});
    const hrefs = await page.locator('a[download]').evaluateAll(ancres =>
      ancres.map(ancre => ancre.getAttribute('href')).filter(Boolean));
    for (const href of hrefs) {
      const destination = new URL(href, url);
      assert.equal(destination.origin, new URL(url).origin, fichier + ' : téléchargement externe inattendu');
      telechargements.add(destination.pathname + destination.search);
    }
  }
  for (const href of telechargements) {
    const reponse = await page.request.head(url + href);
    assert.equal(reponse.status(), 200, 'téléchargement absent ou inaccessible : ' + href);
  }

  for (const [fiche, nom] of [['dans-le-viseur.html', 'dans-le-viseur-guide.pdf'],
                            ['assistant-ia.html', 'assistant-ia-guide.pdf'],
                            ['esquive-en-pixels.html', 'esquive-en-pixels-guide.pdf']]) {
    await page.goto(url + '/' + fiche, {waitUntil: 'domcontentloaded'});
    const lecteur = page.locator('iframe.pdf-reader');
    assert.equal(await lecteur.count(), 1, fiche + ' : lecteur intégré absent');
    assert.ok(await lecteur.getAttribute('title'), fiche + ' : titre d’iframe absent');
    const hauteur = await lecteur.evaluate(el => Math.round(el.getBoundingClientRect().height));
    assert.ok(hauteur >= 380, fiche + ' : lecteur trop bas');
    const href = await lecteur.getAttribute('src');
    assert.ok(href.startsWith('/assets/pdf/' + nom), fiche + ' : source PDF inattendue');
    const reponse = await page.request.get(url + href);
    assert.equal(reponse.status(), 200, fiche + ' : le PDF ne répond pas');
    assert.match(reponse.headers()['content-type'] || '', /^application\/pdf/i);
    const contenu = await reponse.body();
    assert.equal(contenu.subarray(0, 5).toString(), '%PDF-', nom + ' : signature PDF invalide');
    const empreinte = octets => createHash('sha256').update(octets).digest('hex');
    assert.equal(empreinte(contenu), empreinte(readFileSync(resolve(root, 'assets/pdf', nom))), nom);
    assert.ok(await page.locator('a[href^="/assets/pdf/' + nom + '"]').count() >= 2,
      fiche + ' : liens de repli/telechargement absents');
    assert.ok(await page.locator('a[target="_blank"][href^="/assets/pdf/' + nom + '"][rel~="noopener"][rel~="noreferrer"]').count() >= 1,
      fiche + ' : lien vers nouvel onglet sans protection');
    assert.ok(await page.locator('a[download][href^="/assets/pdf/' + nom + '"]').count() >= 1,
      fiche + ' : lien de téléchargement absent');
  }
  assert.deepEqual(erreurs, []);
  console.log(`Site OK : ${pages.length} pages × ${viewports.length} tailles/orientations, images chargées, sans débordement ni erreur JS ; ${telechargements.size} liens de téléchargement, trois lecteurs PDF et leurs replis vérifiés.`);
} finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
}

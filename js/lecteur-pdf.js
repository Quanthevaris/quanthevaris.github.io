/* Quanthevaris — lecteur PDF intégré
   --------------------------------------------------------------------------
   PDF.js est auto-hébergé (/js/pdf.min.js, /js/pdf.worker.min.js) : aucune
   requête vers un tiers, aucune donnée envoyée. Le document est rendu dans
   un canvas, page par page, avec navigation clavier et sommaire par vignettes.
   Sans JavaScript (ou si le rendu échoue), la section affiche un message et
   les liens de téléchargement restent disponibles.
   -------------------------------------------------------------------------- */
(function () {
  'use strict';

  var racine = document.querySelector('[data-lecteur]');
  if (!racine || !window.pdfjsLib) { return; }

  var source = racine.getAttribute('data-document');
  var totalAnnonce = parseInt(racine.getAttribute('data-pages'), 10) || 0;
  var canvas = document.getElementById('pdf-canvas');
  var contexte = canvas ? canvas.getContext('2d') : null;
  var champPage = racine.querySelector('[data-page-courante]');
  var totalLabel = racine.querySelector('[data-pages-total]');
  var boutonPrecedent = racine.querySelector('[data-page-precedente]');
  var boutonSuivant = racine.querySelector('[data-page-suivante]');
  var zoneVignettes = racine.querySelector('[data-vignettes]');
  var statut = racine.querySelector('[data-statut]');
  var pleineLargeur = racine.querySelector('[data-plein-ecran]');

  var documentPdf = null;
  var pageCourante = 1;
  var totalPages = totalAnnonce;
  var renduEnCours = false;
  var renderTask = null;
  var vignettesPreparees = false;

  window.pdfjsLib.GlobalWorkerOptions.workerSrc = '/js/pdf.worker.min.js';

  function majBoutons() {
    if (boutonPrecedent) { boutonPrecedent.disabled = pageCourante <= 1; }
    if (boutonSuivant) { boutonSuivant.disabled = pageCourante >= totalPages; }
    if (champPage) {
      champPage.value = String(pageCourante);
      champPage.max = String(totalPages);
    }
    if (totalLabel) { totalLabel.textContent = String(totalPages); }
    Array.prototype.forEach.call(
      racine.querySelectorAll('.thumb'),
      function (vignette) {
        var numero = parseInt(vignette.getAttribute('data-page'), 10);
        if (numero === pageCourante) {
          vignette.setAttribute('aria-current', 'true');
        } else {
          vignette.removeAttribute('aria-current');
        }
      }
    );
  }

  function annoncer(texte) {
    if (statut) { statut.textContent = texte; }
  }

  function largeurCible() {
    var cadre = canvas.parentElement;
    var utile = Math.min(cadre.clientWidth - 36, 900);
    return Math.max(280, utile);
  }

  function rendre(numero) {
    if (!documentPdf) { return; }
    numero = Math.min(Math.max(1, numero), totalPages);
    pageCourante = numero;
    majBoutons();

    documentPdf.getPage(numero).then(function (page) {
      if (renderTask) {
        try { renderTask.cancel(); } catch (erreur) { /* déjà terminé */ }
      }
      rendre_page(page, numero);
    }).catch(function (erreur) {
      annoncer('La page ' + numero + ' n’a pas pu être affichée. ' + erreur.message);
    });
  }

  function rendre_page(page, numero) {
    var base = page.getViewport({ scale: 1 });
    var ratio = window.devicePixelRatio || 1;
    var echelle = (largeurCible() / base.width) * ratio;
    var viewport = page.getViewport({ scale: echelle });
    canvas.width = Math.floor(viewport.width);
    canvas.height = Math.floor(viewport.height);
    canvas.style.width = Math.floor(viewport.width / ratio) + 'px';
    canvas.style.height = Math.floor(viewport.height / ratio) + 'px';

    renderTask = page.render({ canvasContext: contexte, viewport: viewport });
    annoncer('Page ' + numero + ' sur ' + totalPages + ' · rendu en cours');
    renderTask.promise.then(function () {
      annoncer('Page ' + numero + ' sur ' + totalPages + ' · Dans le viseur, guide de 80 pages');
      preparerVignettes();
    }).catch(function (erreur) {
      if (erreur && erreur.name === 'RenderingCancelledException') { return; }
      annoncer('Le rendu de la page a échoué. Tu peux ouvrir le PDF dans un nouvel onglet.');
    });
  }

  /* Vignettes : rendues après la première page réussie, à la demande. */
  function preparerVignettes() {
    if (vignettesPreparees || !zoneVignettes) { return; }
    vignettesPreparees = true;
    zoneVignettes.innerHTML = '';
    var aFaire = Math.min(totalPages, 80);
    var prochain = 1;

    function suivante() {
      if (prochain > aFaire) { return; }
      var numero = prochain;
      prochain += 1;
      documentPdf.getPage(numero).then(function (page) {
        var base = page.getViewport({ scale: 1 });
        var echelle = 92 / base.width;
        var viewport = page.getViewport({ scale: echelle });
        var vignette = document.createElement('button');
        vignette.type = 'button';
        vignette.className = 'thumb';
        vignette.setAttribute('data-page', String(numero));
        vignette.setAttribute('aria-label', 'Aller à la page ' + numero);
        var canevas = document.createElement('canvas');
        canevas.width = Math.floor(viewport.width);
        canevas.height = Math.floor(viewport.height);
        vignette.appendChild(canevas);
        var numeroLabel = document.createElement('span');
        numeroLabel.textContent = String(numero);
        vignette.appendChild(numeroLabel);
        vignette.addEventListener('click', function () {
          rendre(numero);
          racine.scrollIntoView({ block: 'start' });
        });
        zoneVignettes.appendChild(vignette);
        canevas.getContext('2d') && page.render({
          canvasContext: canevas.getContext('2d'),
          viewport: viewport
        }).promise.catch(function () { /* vignette facultative */ });
        setTimeout(suivante, 16);
      }).catch(function () { setTimeout(suivante, 16); });
    }
    suivante();
  }

  function ouvrir() {
    annoncer('Chargement du document…');
    window.pdfjsLib.getDocument({ url: source }).promise.then(function (pdf) {
      documentPdf = pdf;
      totalPages = pdf.numPages;
      rendre(Math.min(pageCourante, totalPages));
    }).catch(function (erreur) {
      annoncer('Le lecteur n’a pas pu charger le PDF (' + (erreur && erreur.message ? erreur.message : 'erreur réseau') + '). Utilise les liens de téléchargement ci-dessus.');
    });
  }

  if (boutonPrecedent) {
    boutonPrecedent.addEventListener('click', function () { rendre(pageCourante - 1); });
  }
  if (boutonSuivant) {
    boutonSuivant.addEventListener('click', function () { rendre(pageCourante + 1); });
  }
  if (champPage) {
    champPage.addEventListener('change', function () {
      var valeur = parseInt(champPage.value, 10);
      if (!isNaN(valeur)) { rendre(valeur); }
    });
    champPage.addEventListener('keydown', function (evenement) {
      if (evenement.key === 'Enter') {
        var valeur = parseInt(champPage.value, 10);
        if (!isNaN(valeur)) { rendre(valeur); }
      }
    });
  }
  document.addEventListener('keydown', function (evenement) {
    if (!documentPdf) { return; }
    var actif = document.activeElement;
    if (actif && (actif.tagName === 'INPUT' || actif.tagName === 'TEXTAREA')) { return; }
    var zone = racine.getBoundingClientRect();
    if (zone.bottom < 0 || zone.top > window.innerHeight) { return; }
    if (evenement.key === 'ArrowRight' || evenement.key === 'PageDown') {
      evenement.preventDefault();
      rendre(pageCourante + 1);
    } else if (evenement.key === 'ArrowLeft' || evenement.key === 'PageUp') {
      evenement.preventDefault();
      rendre(pageCourante - 1);
    }
  });

  if (pleineLargeur) {
    pleineLargeur.addEventListener('click', function () {
      var cible = racine.querySelector('.reader-stage');
      if (!document.fullscreenElement && cible.requestFullscreen) {
        cible.requestFullscreen().catch(function () { /* refus : ignorer */ });
      } else if (document.exitFullscreen) {
        document.exitFullscreen();
      }
    });
  }

  var redimensionnement = null;
  window.addEventListener('resize', function () {
    if (!documentPdf) { return; }
    clearTimeout(redimensionnement);
    redimensionnement = setTimeout(function () { rendre(pageCourante); }, 220);
  });

  /* Chargement différé : le document ne se charge que si le lecteur approche
     de l'écran, ou immédiatement si le lecteur est déjà visible. */
  if ('IntersectionObserver' in window) {
    var observateur = new IntersectionObserver(function (entrees) {
      entrees.forEach(function (entree) {
        if (!entree.isIntersecting) { return; }
        observateur.disconnect();
        ouvrir();
      });
    }, { rootMargin: '700px 0px' });
    observateur.observe(racine);
  } else {
    ouvrir();
  }
})();

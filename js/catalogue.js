/* Quanthevaris — catalogue filtrable (jeux et guides)
   --------------------------------------------------------------------------
   Recherche instantanée, filtres réels et état partagé par l'URL :
     ?q=fission            pré-remplit la recherche
     ?plateforme=windows   active un filtre
     ?type=guide           filtre de nature, propre aux guides
   Chaque entrée porte les attributs data-titre, data-mots (mots-clés
   normalisés), data-plateformes, data-types et data-date. Une entrée sans
   critère ne s'affiche que si tous les filtres actifs correspondent.
   -------------------------------------------------------------------------- */
(function () {
  'use strict';

  var racine = document.querySelector('[data-catalogue]');
  if (!racine) { return; }

  var champ = racine.querySelector('[data-recherche]');
  var boutonsPlateforme = Array.prototype.slice.call(racine.querySelectorAll('[data-filtre-plateforme]'));
  var boutonsType = Array.prototype.slice.call(racine.querySelectorAll('[data-filtre-type]'));
  var entrees = Array.prototype.slice.call(racine.querySelectorAll('[data-entree]'));
  var compteur = racine.querySelector('[data-compteur]');
  var vide = racine.querySelector('[data-vide]');
  var reinitialiser = racine.querySelector('[data-reinitialiser]');

  var etat = { requete: '', plateforme: 'tout', type: 'tout' };

  /* Normalisation : minuscules, sans accents, sans ponctuation superflue. */
  function normaliser(texte) {
    var resultat = String(texte || '').toLowerCase();
    if (resultat.normalize) {
      resultat = resultat.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    }
    return resultat.replace(/['’\-/]/g, ' ').replace(/\s+/g, ' ').trim();
  }

  function motsDe(texte) {
    return normaliser(texte).split(' ').filter(function (mot) { return mot.length > 0; });
  }

  function correspond(entree, requete) {
    if (!requete) { return true; }
    var champs = [
      entree.getAttribute('data-titre'),
      entree.getAttribute('data-mots'),
      entree.getAttribute('data-plateformes')
    ].join(' ');
    var reference = normaliser(champs);
    /* Chaque mot saisi doit apparaître (recherche par mots, tolérante aux accents). */
    return motsDe(requete).every(function (mot) { return reference.indexOf(mot) !== -1; });
  }

  function plateformes(entree) {
    return (entree.getAttribute('data-plateformes') || '').split(/\s+/);
  }

  function types(entree) {
    return (entree.getAttribute('data-types') || '').split(/\s+/);
  }

  function appliquer() {
    var visibles = 0;
    entrees.forEach(function (entree) {
      var ok = correspond(entree, etat.requete);
      if (ok && etat.plateforme !== 'tout') {
        ok = plateformes(entree).indexOf(etat.plateforme) !== -1;
      }
      if (ok && etat.type !== 'tout') {
        ok = types(entree).indexOf(etat.type) !== -1;
      }
      entree.hidden = !ok;
      if (ok) { visibles += 1; }
    });

    if (compteur) {
      var total = entrees.length;
      if (visibles === total) {
        compteur.textContent = total + (total > 1 ? ' entrées publiées' : ' entrée publiée');
      } else {
        compteur.textContent = visibles + ' sur ' + total +
          (total > 1 ? ' entrées affichées' : ' entrée affichée');
      }
    }
    if (vide) { vide.hidden = visibles !== 0; }
    if (reinitialiser) { reinitialiser.hidden = visibles === entrees.length; }

    boutonsPlateforme.forEach(function (bouton) {
      bouton.setAttribute('aria-pressed', bouton.getAttribute('data-filtre-plateforme') === etat.plateforme ? 'true' : 'false');
    });
    boutonsType.forEach(function (bouton) {
      bouton.setAttribute('aria-pressed', bouton.getAttribute('data-filtre-type') === etat.type ? 'true' : 'false');
    });
  }

  function synchroniserUrl() {
    if (!window.history || !window.history.replaceState) { return; }
    var base = window.location.pathname;
    var parametres = [];
    if (etat.requete) { parametres.push('q=' + encodeURIComponent(etat.requete)); }
    if (etat.plateforme !== 'tout') { parametres.push('plateforme=' + encodeURIComponent(etat.plateforme)); }
    if (etat.type !== 'tout') { parametres.push('type=' + encodeURIComponent(etat.type)); }
    var url = base + (parametres.length ? '?' + parametres.join('&') : '') + window.location.hash;
    try {
      window.history.replaceState(null, '', url);
    } catch (erreur) { /* fichier local : ignorer */ }
  }

  /* Valeurs initiales lues dans l'URL (liens partageables). */
  (function lireUrl() {
    var parametres = new URLSearchParams(window.location.search);
    var requete = parametres.get('q');
    var plateforme = parametres.get('plateforme');
    var type = parametres.get('type');
    var html = document.documentElement;
    if (requete) {
      etat.requete = requete;
      if (champ) { champ.value = requete; }
    }
    if (plateforme && boutonsPlateforme.some(function (b) {
      return b.getAttribute('data-filtre-plateforme') === plateforme;
    })) {
      etat.plateforme = plateforme;
    }
    if (type && boutonsType.some(function (b) {
      return b.getAttribute('data-filtre-type') === type;
    })) {
      etat.type = type;
    }
    if (html && html.classList) { html.classList.add('js'); }
    appliquer();
  })();

  if (champ) {
    champ.addEventListener('input', function () {
      etat.requete = champ.value;
      appliquer();
      synchroniserUrl();
    });
    champ.addEventListener('keydown', function (evenement) {
      if (evenement.key === 'Escape' && champ.value) {
        evenement.stopPropagation();
        champ.value = '';
        etat.requete = '';
        appliquer();
        synchroniserUrl();
      }
    });
  }

  boutonsPlateforme.forEach(function (bouton) {
    bouton.addEventListener('click', function () {
      var valeur = bouton.getAttribute('data-filtre-plateforme');
      etat.plateforme = etat.plateforme === valeur && valeur !== 'tout' ? 'tout' : valeur;
      appliquer();
      synchroniserUrl();
    });
  });

  boutonsType.forEach(function (bouton) {
    bouton.addEventListener('click', function () {
      var valeur = bouton.getAttribute('data-filtre-type');
      etat.type = etat.type === valeur && valeur !== 'tout' ? 'tout' : valeur;
      appliquer();
      synchroniserUrl();
    });
  });

  if (reinitialiser) {
    reinitialiser.addEventListener('click', function () {
      etat = { requete: '', plateforme: 'tout', type: 'tout' };
      if (champ) { champ.value = ''; champ.focus(); }
      appliquer();
      synchroniserUrl();
    });
  }
})();

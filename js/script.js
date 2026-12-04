/* Quanthevaris — interactions du site
   --------------------------------------------------------------------------
   - menu mobile (ouverture, Échap, clic extérieur, redimensionnement)
   - année du pied de page et heure de dernière construction
   - révélation discrète des blocs au défilement (désactivable, sans JS : rien)
   Aucune dépendance, aucun cookie. La mesure d'audience est isolée dans
   audience.js ; le catalogue, la visionneuse et le lecteur PDF ont leurs
   propres fichiers, chargés uniquement par les pages qui en ont besoin.
   -------------------------------------------------------------------------- */
(function () {
  'use strict';

  function reduireMouvement() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  /* ---------- Menu mobile ---------- */
  function menu() {
    var burger = document.querySelector('.burger');
    var navLinks = document.querySelector('.nav-links');
    if (!burger || !navLinks) { return; }
    var mqMobile = window.matchMedia('(max-width: 720px)');

    function estOuvert() { return navLinks.classList.contains('open'); }

    function ouvrir() {
      navLinks.classList.add('open');
      burger.setAttribute('aria-expanded', 'true');
      burger.setAttribute('aria-label', 'Fermer le menu');
      if (mqMobile.matches) { document.body.classList.add('nav-open'); }
    }

    function fermer(rendreLeFocus) {
      if (!estOuvert()) { return; }
      navLinks.classList.remove('open');
      burger.setAttribute('aria-expanded', 'false');
      burger.setAttribute('aria-label', 'Ouvrir le menu');
      document.body.classList.remove('nav-open');
      if (rendreLeFocus) { burger.focus(); }
    }

    if (burger.getAttribute('aria-controls') && !navLinks.id) {
      navLinks.id = burger.getAttribute('aria-controls');
    }

    burger.addEventListener('click', function () {
      if (estOuvert()) { fermer(false); } else { ouvrir(); }
    });

    navLinks.addEventListener('click', function (event) {
      if (event.target.closest('a')) { fermer(false); }
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && estOuvert()) { fermer(true); }
    });

    document.addEventListener('click', function (event) {
      if (!estOuvert()) { return; }
      if (navLinks.contains(event.target) || burger.contains(event.target)) { return; }
      fermer(false);
    });

    if (typeof mqMobile.addEventListener === 'function') {
      mqMobile.addEventListener('change', function (event) {
        if (!event.matches) { fermer(false); }
      });
    }
  }

  /* ---------- Pied de page ---------- */
  function piedDePage() {
    var annee = document.getElementById('year');
    if (annee) { annee.textContent = new Date().getFullYear(); }
    var build = document.querySelector('[data-build-date]');
    if (build) {
      var date = new Date(build.getAttribute('data-build-date'));
      if (!isNaN(date.getTime())) {
        build.textContent = 'Édition du ' + date.toLocaleDateString('fr-FR', {
          day: '2-digit', month: 'long', year: 'numeric'
        });
      }
    }
  }

  /* ---------- Révélation au défilement ---------- */
  function revelation() {
    var blocs = Array.prototype.slice.call(document.querySelectorAll('.reveal'));
    if (!blocs.length) { return; }
    if (reduireMouvement() || !('IntersectionObserver' in window)) { return; }
    blocs.forEach(function (bloc) { bloc.classList.add('will-reveal'); });
    var observateur = new IntersectionObserver(function (entrees) {
      entrees.forEach(function (entree) {
        if (!entree.isIntersecting) { return; }
        entree.target.classList.add('is-in');
        observateur.unobserve(entree.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
    blocs.forEach(function (bloc) { observateur.observe(bloc); });
  }

  function init() {
    menu();
    piedDePage();
    revelation();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

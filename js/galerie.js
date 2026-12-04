/* Quanthevaris — visionneuse d'images (galeries)
   --------------------------------------------------------------------------
   Chaque bouton .shot porte data-full (image grande), data-caption et
   data-label. La visionneuse est construite à la demande : sans JavaScript,
   les boutons restent inertes mais les légendes visibles ne disparaissent pas.
   Clavier : flèches gauche/droite, Home/Fin, Échap pour fermer.
   -------------------------------------------------------------------------- */
(function () {
  'use strict';

  var boutons = Array.prototype.slice.call(document.querySelectorAll('[data-galerie] .shot'));
  if (!boutons.length) { return; }

  var indexCourant = 0;
  var dernierFocus = null;
  var boite = null;

  function construire(liste) {
    boite = document.createElement('div');
    boite.className = 'lightbox';
    boite.setAttribute('role', 'dialog');
    boite.setAttribute('aria-modal', 'true');
    boite.setAttribute('aria-label', 'Galerie d’images');
    boite.hidden = true;
    boite.innerHTML =
      '<div class="lightbox-top">' +
        '<span class="lightbox-count" aria-live="polite"></span>' +
        '<button type="button" class="lightbox-close" data-fermer>Fermer <kbd>Échap</kbd></button>' +
      '</div>' +
      '<div class="lightbox-stage"><img alt=""></div>' +
      '<div class="lightbox-foot">' +
        '<p class="lightbox-caption"></p>' +
        '<div class="lightbox-nav">' +
          '<button type="button" data-precedent aria-label="Image précédente">' +
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="m15 18-6-6 6-6"/></svg>' +
          '</button>' +
          '<button type="button" data-suivant aria-label="Image suivante">' +
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="m9 18 6-6-6-6"/></svg>' +
          '</button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(boite);

    boite.querySelector('[data-fermer]').addEventListener('click', fermer);
    boite.querySelector('[data-precedent]').addEventListener('click', function () { afficher(indexCourant - 1); });
    boite.querySelector('[data-suivant]').addEventListener('click', function () { afficher(indexCourant + 1); });
    boite.addEventListener('click', function (evenement) {
      if (evenement.target === boite || evenement.target.classList.contains('lightbox-stage')) { fermer(); }
    });
  }

  function afficher(index) {
    var total = boutons.length;
    indexCourant = (index + total) % total;
    var bouton = boutons[indexCourant];
    var image = boite.querySelector('.lightbox-stage img');
    var pleine = bouton.getAttribute('data-full');
    var titre = bouton.getAttribute('data-caption') || '';
    image.src = pleine;
    image.alt = bouton.getAttribute('data-alt') || titre;
    boite.querySelector('.lightbox-caption').textContent = titre;
    boite.querySelector('.lightbox-count').textContent =
      String(indexCourant + 1).padStart(2, '0') + ' / ' + String(total).padStart(2, '0') +
      (bouton.getAttribute('data-label') ? ' · ' + bouton.getAttribute('data-label') : '');
  }

  function ouvrir(index) {
    if (!boite) { construire(); }
    dernierFocus = document.activeElement;
    boite.hidden = false;
    document.documentElement.style.overflow = 'hidden';
    afficher(index);
    boite.querySelector('[data-fermer]').focus();
  }

  function fermer() {
    if (!boite || boite.hidden) { return; }
    boite.hidden = true;
    document.documentElement.style.overflow = '';
    if (dernierFocus && dernierFocus.focus) { dernierFocus.focus(); }
  }

  boutons.forEach(function (bouton, index) {
    bouton.addEventListener('click', function () { ouvrir(index); });
  });

  document.addEventListener('keydown', function (evenement) {
    if (!boite || boite.hidden) { return; }
    if (evenement.key === 'Escape') {
      evenement.preventDefault();
      fermer();
    } else if (evenement.key === 'ArrowRight') {
      evenement.preventDefault();
      afficher(indexCourant + 1);
    } else if (evenement.key === 'ArrowLeft') {
      evenement.preventDefault();
      afficher(indexCourant - 1);
    } else if (evenement.key === 'Home') {
      evenement.preventDefault();
      afficher(0);
    } else if (evenement.key === 'End') {
      evenement.preventDefault();
      afficher(boutons.length - 1);
    } else if (evenement.key === 'Tab') {
      /* Piège de focus : la boîte ne contient que trois boutons. */
      var focusables = boite.querySelectorAll('button');
      var premier = focusables[0];
      var dernier = focusables[focusables.length - 1];
      if (evenement.shiftKey && document.activeElement === premier) {
        evenement.preventDefault();
        dernier.focus();
      } else if (!evenement.shiftKey && document.activeElement === dernier) {
        evenement.preventDefault();
        premier.focus();
      }
    }
  });
})();

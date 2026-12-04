# Bilan de la refonte — 4 décembre 2026

Ce document décrit exactement ce qui a été fait, comment c'est vérifié, et ce qui reste à faire
pour publier. Les fichiers et les chiffres cités sont ceux du dépôt ; les tests indiqués ont
réellement été exécutés. Rien n'est présenté comme testé sans l'avoir été.

---

## 1. Ce qui a changé

- **Une nouvelle direction artistique**, pas un rafraîchissement. Le bleu nuit, le cyan et le
  papier restent, mais le site change de registre : typographie éditoriale (Fraunces en titres
  expressifs, Inter en texte, JetBrains Mono pour les données), compositions asymétriques,
  filets et numérotation façon planche technique, blancs généreux. Disparition des grilles de
  « cartes » répétées au profit de listes éditoriales et de fiches.
- **Le contenu est réorganisé en quatre familles nettes** : jeux, guides, carnet, atelier.
  « Dans le viseur » est présenté partout comme un **guide**, jamais comme un jeu.
- **Un seul univers visuel** appliqué aux douze pages existantes (en-tête, navigation, pied de
  page, boutons, alertes) sans supprimer aucun contenu.
- **Des pages nouvelles** : MIRRORYN, Dans le viseur, le carnet et ses billets, l'atelier.
- **De vraies interactions** : recherche et filtres fonctionnels, visionneuse d'images,
  lecteur PDF, menu mobile, page active. Aucun bouton factice.
- **Une traçabilité honnête** : tailles et empreintes mesurées sur les fichiers réels, état de
  développement du prototype décrit sans emphase, captures du prototype signalées comme telles.

### Décisions prises (et pourquoi)

| Sujet | Décision |
| --- | --- |
| Distribution de MIRRORYN | GitHub Releases (les binaires pèsent 74 à 109 Mo), script de publication fourni dans `_maintenance/`. |
| Captures de MIRRORYN | Celles du prototype : la version exportée n'a pas pu être rendue dans l'environnement de travail (pas de pilote graphique). Chaque légende et un encadré le disent. |
| Lecteur PDF | PDF.js **auto-hébergé** (aucune requête vers un tiers), plutôt qu'une iframe ou un service externe. |
| Kit « Dans le viseur » | Kit de démarrage de 7 fichiers, présenté comme tel ; le jeu complet est dans les annexes du PDF. |
| Carnet | Pages HTML autonomes, pas de générateur : trois billets maximum par publication, l'ajout d'un billet est expliqué dans le README. |
| Mesure d'audience | Inchangée (GoatCounter, sans cookie), chemins des nouvelles pages ajoutés uniquement pour les pages publiques mesurables. |

---

## 2. Pages nouvelles

| Fichier | Contenu |
| --- | --- |
| `mirroryn.html` | Fiche complète du jeu : principe du miroir, boucle de jeu, galerie interactive, commandes, fiche technique, deux téléchargements (Windows / Linux), installation, avertissement de contenu, licence, état du développement, empreintes SHA-256 dépliables. |
| `dans-le-viseur.html` | Fiche du guide : couverture fidèle, présentation du jeu enseigné, sommaire en quatre phases, **les 20 étapes**, galerie de captures, lecteur PDF intégré avec vignettes, aperçus de pages, kit de démarrage, fiche technique, droits d'usage. |
| `carnet.html` | Liste des billets, architecture prête pour les suivants. |
| `carnet/mirroryn-cellule-01.html` | Note de fabrication sur la mécanique du miroir. |
| `carnet/dans-le-viseur-20-etapes.html` | Note sur la méthode des 20 étapes et la balistique. |
| `carnet/publier-un-executable.html` | Note sur les licences, les empreintes et les avertissements Windows. |
| `atelier.html` | Présentation de la démarche : ce que fait l'atelier, ce qu'il ne fait pas, comment le site est fabriqué, transparence sur les outils. |
| `BILAN.md` | Ce document. |

Toutes les dates, tailles et empreintes sont réelles ; aucune statistique, aucun avis, aucun
compteur, aucune biographie inventée.

---

## 3. Pages améliorées

| Page | Ce qui a changé |
| --- | --- |
| `index.html` | Réécrite : héros éditorial (« Des jeux, des guides, un atelier »), schéma de réflexion en SVG, MIRRORYN à la une avec les deux plateformes, catalogue en liste éditoriale, guides, notes du carnet, bandeau de contact. Chiffres réels (5 jeux, 4 guides). |
| `jeux.html` | Catalogue éditorial : numérotation, genre, résumé, plateformes, capture réelle ; recherche instantanée (insensible aux accents), filtres Windows/Linux, état vide, URL partageable. **Une seule entrée MIRRORYN**, avec les deux plateformes. |
| `guides.html` | Bibliothèque de quatre guides, filtre par niveau, recherche, rappel clair des licences et de la différence entre PDF et code. |
| `fission-arena.html`, `sleep-my-little-one*.html`, `esquive-en-pixels.html`, `assistant-ia.html`, `guide-assistant-ia.html`, `contact.html`, `mentions-legales.html`, `confidentialite.html`, `404.html` | Nouvelle en-tête et nouveau pied de page cohérents (navigation à six entrées, colonne « dernières sorties »), page active correcte, avertissement de santé de FISSION ARENA transformé en encadré éditorial lisible (l'ancien fond rouge saturé nuisait à la lecture). Aucun contenu supprimé. |
| `mentions-legales.html` | Sections ajoutées pour MIRRORYN, le guide « Dans le viseur » et le lecteur PDF (PDF.js, Apache 2.0). |
| `LICENCES-TIERS.txt` | Mention de PDF.js. |
| `css/style.css` | Réécrite : jetons de couleur et de typographie, polices auto-hébergées, composants éditoriaux (fiches, listes, sommaire, lecteur, galerie), thèmes de compatibilité pour les anciennes pages. Contrastes recalculés. |
| `README.md` | Mise à jour : structure, ajout d'un billet, publication d'une version MIRRORYN, commandes de vérification. |

---

## 4. Interactions

| Interaction | Comportement |
| --- | --- |
| Menu mobile | Ouverture par bouton, fermeture par Échap, clic extérieur, retour du focus ; panneau plein largeur opaque et défilable. |
| Page active | `aria-current="page"` sur la section en cours (jeux, guides, carnet, atelier, contact). |
| Catalogue | Recherche instantanée mot à mot, insensible aux accents et à la casse ; filtres de plateforme et de niveau cumulables ; compteur « x sur y » ; état vide avec bouton de remise à zéro ; état reflété dans l'URL (`?q=`, `?plateforme=`, `?type=`). |
| Galerie | Ouverture au clic, flèches gauche/droite, Home/Fin, Échap, piège de focus, retour du focus au bouton d'origine, légende et compteur. |
| Lecteur PDF | Rendu page par page, champ de numéro de page, boutons précédent/suivant, flèches du clavier, sommaire de 80 vignettes, plein écran, redimensionnement automatique. Chargé seulement à l'approche de la section. |
| Révélation au défilement | Discrète, désactivée si `prefers-reduced-motion` ou sans `IntersectionObserver` ; sans JavaScript, tout reste visible. |
| Liens croisés | Chaque page renvoie vers les projets liés (article ↔ projet, jeu ↔ autres jeux, guide ↔ autres guides). |

Aucun bouton décoratif : chaque bouton présent a un effet vérifié.

---

## 5. Changements graphiques

- **Palette** : bleu nuit `#060b14`, cyan `#00d2ff` (contraste 10,9:1 sur le fond), blanc cassé
  `#eef2f6`, gris froid `#8698a9` (6,6:1). Ambre `#f5b544` réservé aux avertissements et aux
  points d'accent. Le rouge saturé des alertes est remplacé par des filets ambre plus lisibles.
- **Typographie** : Fraunces (titres, axe optique 144 pour les grands corps), Inter variable
  (texte), JetBrains Mono (données techniques, numérotation, empreintes). Trois fichiers WOFF2
  auto-hébergés, préchargés, aucune requête vers un service de polices.
- **Mise en page** : colonne éditoriale décalée, filets d'un pixel, numérotation `01`, `G01`,
  `fig. 01`, grille technique très discrète en fond de héros, schéma de réflexion en SVG.
- **Détails d'interface technique** : encarts « capture du prototype », fiches techniques en
  listes de définitions, empreintes en blocs dépliables, badges de plateforme.
- **Ce qui a été évité volontairement** : glassmorphism systématique, dégradés multicolores,
  emojis décoratifs, animations gratuites, faux témoignages, compteurs inventés, grilles de
  cartes répétées.
- **Visuels produits** : images de partage 1200 × 630 pour l'accueil, MIRRORYN, le guide, le
  carnet ; favicons et icône Apple retracés à partir du logotype ; captures extraites du PDF
  du guide et du prototype de MIRRORYN.

---

## 6. Optimisations techniques

- **HTML sémantique** : `header`, `nav`, `main`, `article`, `aside`, `figure`, un seul `h1` par
  page, hiérarchie de titres sans saut, listes de définitions pour les fiches.
- **CSS moderne** : variables, `clamp()`, `grid`/`flex`, `:focus-visible`, `color-scheme`.
  Une seule feuille de style, aucun framework.
- **JavaScript natif** : quatre modules indépendants (`script.js`, `catalogue.js`, `galerie.js`,
  `lecteur-pdf.js`), chargés uniquement par les pages qui en ont besoin. Aucune dépendance
  d'exécution en dehors de PDF.js, lui aussi local.
- **Images** : WebP avec repli JPEG/PNG (`<picture>`), `width`/`height` déclarés (pas de saut de
  mise en page), `loading="lazy"` partout sauf les visuels de tête, `fetchpriority="high"` sur
  les deux héros. Captures du guide recompressées (qualité 76) : 1,4 Mo pour 14 fichiers.
- **Chargement** : polices préchargées, lecteur PDF chargé à l'approche de la section (700 px),
  scripts en fin de page.
- **Sécurité** : CSP par page régénérée (`default-src 'none'`, `script-src 'self'` avec
  empreintes JSON-LD, `worker-src 'self'` pour PDF.js, `frame-src 'none'`), `referrer`
  `no-referrer`, aucun script inline exécutable, aucun attribut `on*`.
- **Référencement** : titres et descriptions uniques, canoniques, Open Graph et Twitter Card
  avec image dédiée et texte alternatif, JSON-LD (`WebSite`, `Person`, `VideoGame`, `Book`,
  `BlogPosting`, `AboutPage`), sitemap de 20 URL à jour, `robots.txt` inchangé.
- **Accessibilité** : lien d'évitement, focus visible 2 px, contrastes vérifiés, `alt` sur toutes
  les images, `aria-expanded`/`aria-controls` sur le menu, `aria-pressed` sur les filtres,
  `aria-live` sur les compteurs de résultat et le statut du lecteur, `prefers-reduced-motion`
  respecté, navigation clavier complète de la galerie et du lecteur.
- **Confidentialité** : aucune nouvelle ressource distante, aucun cookie, aucun stockage ajouté
  (la galerie et le lecteur n'écrivent rien). GoatCounter reste la seule mesure, inchangée.
  **C'est le site lui-même qui sollicite GoatCounter lors d'une visite** : ce n'est pas un outil
  ajouté pendant cette refonte, mais ce n'est pas rien — la politique de confidentialité le
  décrit, et la désactivation consiste à vider `CONFIG.endpoint` dans `js/audience.js`.
- **Poids des pages** (mesuré dans Chromium, tout compris, hors PDF) : accueil 556 Ko, jeux
  485 Ko, MIRRORYN 361 Ko, carnet 288 Ko. Le guide ajoute le PDF (0,9 Mo), chargé seulement à
  l'approche du lecteur.

---

## 7. Tests réellement effectués

Tous les contrôles ci-dessous ont été lancés dans cet environnement, le 4 décembre 2026.

### Contrôles statiques (Python)

| Commande | Résultat |
| --- | --- |
| `python _maintenance/test-securite.py` | 5 tests OK (CSP resynchronisée, aucun gestionnaire inline, actions CI épinglées, lecteur PDF sans cadre tiers). |
| `python _maintenance/securiser-pages.py --check` | Politiques vérifiées. |
| `python _maintenance/test-site.py` | 18 tests OK (liens et ancres, indexabilité, identifiants uniques, licences, cohérence des métadonnées). |
| `python _maintenance/test-pages-nouvelles.py` | 15 tests OK (empreintes, tailles, licences, captures signalées, guide distinct du jeu, liens des fichiers réels, sitemap). |
| `python _maintenance/test-sleep.py`, `test-sleep2.py`, `test-sleep3.py` | OK. |
| `python _maintenance/test-livraison-ia.py`, `test-editorial.py` | OK (avec les dépendances `pypdf`/`pymupdf`). |
| `python _maintenance/construire-kit-*.py --check` | Les quatre kits sont à jour. |
| `node --test _audience/test-audience.mjs` | 14 tests OK. |
| `node --check` sur les six fichiers JS | OK. |

### Contrôles dans un vrai navigateur (Chromium headless)

`node --test _maintenance/test-navigation.mjs` — 5 tests OK :

1. **12 pages × 3 largeurs (1440, 820, 390 px)** : aucune erreur JavaScript, aucun débordement
   horizontal.
2. **Galerie** : ouverture, image suivante/précédente, fermeture par Échap, focus rendu.
3. **Catalogue** : recherche (dont chaîne accentuée mal orthographiée), état vide, remise à zéro,
   filtre Linux, lecture de l'URL `?q=`.
4. **Menu mobile** : ouverture, `aria-expanded`, Échap, navigation, page active.
5. **Lecteur PDF** : première page rendue (canvas 810 × 1146), 80 vignettes générées, changement
   de page vérifié par comparaison des pixels. L'attente après le clic est conditionnelle (elle
   guette le changement réel du canevas, avec 30 s de marge) et non plus une pause de 1,2 s :
   cette pause fixe faisait échouer le test environ une fois sur dix sur une machine chargée.

### Vérifications manuelles (captures d'écran relues)

Accueil, jeu, guides, MIRRORYN, Dans le viseur, carnet, article, atelier, menu mobile ouvert,
lecteur PDF, focus visible, anciennes pages (FISSION ARENA, assistant IA). Les défauts trouvés
ainsi ont été corrigés : avertissement rouge saturé, titre MIRRORYN mal composé, lien « Lire le
billet » qui se cassait sur trois lignes, pied de page incohérent entre pages.

### Liens et fichiers

- Tous les liens internes et toutes les ancres de **toutes** les pages (y compris le carnet) :
  aucun lien mort.
- Toutes les ressources référencées (`img`, `srcset`, scripts, PDF, ZIP, licences) : présence
  vérifiée sur le disque.
- Liens externes : **non vérifiables depuis cet environnement** (seuls GitHub, npm et PyPI sont
  accessibles). Les liens GitHub ont été contrôlés par l'API ; les autres (CNIL, Ollama, Python,
  GoatCounter, Légifrance, Google, dataprivacyframework) sont inchangés depuis avant la refonte.

---

## 8. Problèmes rencontrés (et ce qu'ils impliquent)

1. **Les pièces jointes de la version GitHub de MIRRORYN manquent encore.** La version
   `mirroryn-cellule-01` et son étiquette **ont été créées le 4 décembre 2026** (identifiant
   469542025, <https://github.com/Quanthevaris/quanthevaris.github.io/releases/tag/mirroryn-cellule-01>),
   mais les deux archives n'ont pas pu y être téléversées : GitHub reçoit les pièces jointes
   sur `uploads.github.com`, un hôte inaccessible depuis l'environnement de travail, réservé
   à `github.com`, `api.github.com`, npm et PyPI. Les deux boutons de téléchargement pointent
   donc pour l'instant vers une page 404. **La page du jeu l'annonce explicitement**, et le
   script `_maintenance/publier-release-mirroryn.py` — rendu *reprenable* : il détecte une
   version existante sans pièces jointes et envoie seulement celles qui manquent — termine le
   travail en une commande. Les archives vérifiées se trouvent dans `google_drive/`
   (ignoré par Git) : `MIRRORYN_Windows64.zip` et `MIRRORYN_Linux64.zip`, empreintes conformes
   à celles affichées sur la page.
2. **Les captures de MIRRORYN sont celles du prototype.** L'environnement de travail n'a ni
   pilote graphique ni droits d'installation : le jeu exporté n'a pas pu être capturé. La page
   l'écrit deux fois plutôt que de faire passer des images pour des captures récentes.
3. **Les binaires n'ont pas été exécutés sur leur système cible.** Le binaire Linux est exécuté
   en mode sans écran (le moteur Godot 4.7.2 démarre), mais aucun rendu n'a pu être observé, et
   le `.exe` Windows n'a pas de machine Windows à disposition ici.
4. **Chromium du dépôt meurt après une page.** Contournement : un navigateur par test dans
   `test-navigation.mjs`. Cette instabilité appartient à l'environnement d'exécution, pas au site.
5. **`guide-assistant-ia.html` reste à part.** C'est une version imprimable générée par un
   outil dédié (`_maintenance/guide-ia/`) : elle garde sa mise en page, n'affiche pas le menu du
   site et n'est pas comptée dans l'audience. Je ne l'ai pas réécrite pour ne pas casser le
   générateur ni le PDF qu'elle produit.
6. **`dans-le-viseur.pdf` en double à la racine.** Le PDF existe à la fois dans `assets/pdf/` et
   à la racine. Je l'ai laissé pour ne rien supprimer, mais la racine est le bon emplacement
   seulement si un lien historique y pointe. Ce n'est pas le cas : les liens de la refonte
   pointent tous vers `assets/pdf/dans-le-viseur-guide.pdf`.

---

## 9. Fichiers manquants ou à produire

| Élément | État |
| --- | --- |
| `MIRRORYN_Windows64.zip`, `MIRRORYN_Linux64.zip` en ligne | **Version créée, pièces jointes à envoyer** : tag `mirroryn-cellule-01`, version publiée le 4 décembre 2026, archives présentes dans `google_drive/` avec les bonnes empreintes mais absentes des pièces jointes. |
| Capture de la version 1.0 de MIRRORYN | **Absente** : le prototype est documenté, pas la version exportée. À remplacer dès qu'une capture pourra être faite. |
| `02_vue_directe_ennemi_present.png` | La quatrième capture du prototype n'a pas été récupérée (le fichier n'était pas présent localement). La galerie en compte quatre : trois du prototype et une vue directe produite à partir des mêmes artefacts. |
| Pièces jointes `.png` des captures de la galerie | Les boutons de la visionneuse ouvrent la version `.jpg` (qualité pleine) ; pas de `.png` pour MIRRORYN. |
| Projet Godot source de MIRRORYN | **Non publié** : seuls les exécutables le sont. C'est écrit dans la licence et dans le carnet. |
| ISBN des guides | **Aucun** : mentionné tel quel dans les fiches techniques. |

Aucun lien de la refonte ne pointe vers un fichier de cette liste sans le dire.

---

## 10. Publier sur GitHub Pages

Le site est publié depuis la branche `main` du dépôt
`Quanthevaris/quanthevaris.github.io` (GitHub Pages, réglage « Deploy from a branch »).
Étapes, dans l'ordre :

```bash
# 1. Se placer sur la branche de travail, vérifier l'état
git status
git add -A
git commit -m "Refonte éditoriale : MIRRORYN, Dans le viseur, carnet, atelier"

# 2. Vérifier localement (mêmes commandes que la CI)
python _maintenance/securiser-pages.py --check
python _maintenance/test-site.py
python _maintenance/test-pages-nouvelles.py
node --test _maintenance/test-navigation.mjs

# 3. Fusionner dans main puis pousser
git checkout main
git merge --no-ff <branche-de-travail>
git push origin main
```

La CI (`.github/workflows/verifier-site.yml`) relance automatiquement l'ensemble des contrôles
sur `main` et sur les branches `arena/**`.

**Publier la version de MIRRORYN** (à faire une fois, depuis une machine connectée avec `gh`) :

```bash
python _maintenance/publier-release-mirroryn.py \
    --windows MIRRORYN_Windows64.zip --linux MIRRORYN_Linux64.zip
```

Le script reprend une version existante incomplète : il compare les pièces jointes déjà en
ligne à celles fournies et n'envoie que les manquantes. Le 4 décembre 2026, la version a été
créée mais l'envoi des archives a échoué, faute d'accès à `uploads.github.com` ; les archives
se trouvent dans `google_drive/` (ignoré par Git), prêtes pour cette reprise.

Puis, dans `mirroryn.html`, retirer le paragraphe « État vérifié le 4 décembre 2026 » qui signale
que les archives ne sont pas encore en ligne, et relancer `securiser-pages.py` (l'empreinte CSP
ne change pas, mais autant garder l'habitude). Le test `test-release-documentee` de
`_maintenance/test-pages-nouvelles.py` contrôle cette mention : il passe aussi bien avec les
archives en ligne qu'avant, tant que la page dit la vérité.

**Après publication**, contrôler dans un navigateur :

1. `https://quanthevaris.github.io/` — héros, images, polices.
2. `/mirroryn.html` — les deux boutons téléchargent bien les archives.
3. `/dans-le-viseur.html` — le lecteur PDF affiche la page 1 et les vignettes.
4. `/jeux.html` — la recherche et le filtre Linux fonctionnent.
5. Sur téléphone — le menu s'ouvre, aucune barre de défilement horizontale.
6. `https://quanthevaris.github.io/sitemap.xml` — les 20 URL sont à jour.

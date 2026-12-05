# quanthevaris.github.io

Site statique de **Quanthevaris**, atelier indépendant de création numérique. Il présente des
jeux à télécharger (Windows pour toute la sélection ; MIRRORYN aussi sous Linux), des projets
logiciels et trois guides pour apprendre à programmer. Les contenus actuellement publiés sont
gratuits. Le site est publié via GitHub Pages, sans dépendance à l'exécution ni cookie ; une
mesure d'audience agrégée GoatCounter, sans profil individuel, est configurée (voir plus bas).

## Structure

```
├── index.html                  Accueil et présentation de l'atelier
├── jeux.html                   Catalogue des cinq jeux (MIRRORYN, FISSION ARENA et trilogie SLEEP)
├── guides.html                 Bibliothèque des trois guides
├── mirroryn.html               Fiche MIRRORYN — Cellule 01 (Windows/Linux, commandes, empreintes)
├── dans-le-viseur.html         Fiche du guide (80 pages, PDF et kit ZIP)
├── assistant-ia.html           Fiche du guide « Assistant IA local — Python et Ollama »
├── guide-assistant-ia.html     Guide HTML complet, lisible en ligne et imprimable
├── esquive-en-pixels.html      Fiche du guide « Esquive en Pixels »
├── fission-arena.html          Fiche du jeu FISSION ARENA
├── sleep-my-little-one*.html   Fiches des trois jeux SLEEP et page de la trilogie
├── contact.html                Contact
├── mentions-legales.html       Mentions légales
├── confidentialite.html        Politique de confidentialité
├── 404.html                    Page introuvable (gérée par GitHub Pages)
├── robots.txt · sitemap.xml    Référencement
├── site.webmanifest            Manifeste (icônes / thème)
├── LICENCES-TIERS.txt          Notices du site (Inter, Lucide / Feather, lecteur PDF natif)
├── LICENSE                     Licence MIT du code seul (périmètre : assets/pdf/LICENCE-MIT.txt)
├── css/style.css               Feuille de style du site
├── js/script.js                Menu mobile et année du pied de page
├── js/impression-guide.js      Bouton d'impression du guide HTML
├── js/audience.js              Mesure d'audience GoatCounter minimale
├── assets/
│   ├── fonts/                  Inter (WOFF2) et licence OFL
│   ├── img/                    Favicons, images Open Graph, aperçus et captures
│   ├── jeux/                   Jeux, archives MIRRORYN, fiches et notices de licence
│   ├── code/                   Kits de code téléchargeables
│   └── pdf/                    Guides PDF
├── _kit-viseur/                Sources utilisées pour construire le kit du guide
├── _exe*/                      Kits de fabrication des exécutables (non publiés par Pages)
├── _audience/                  Mode d'emploi, analyse de confidentialité et tests
├── _maintenance/               Génération, contrôles, sécurité et tests du site
└── .github/workflows/          Vérifications et fabrication des exécutables (GitHub Actions)
```

Les rubriques « Carnet » et « Atelier » ne sont pas publiées : aucun contenu correspondant
n'existe dans ce dépôt. La présentation de l'atelier est sur la page d'accueil.

## Publier une version de MIRRORYN

Les exécutables décompressés font environ 109 Mo (Windows) et 74 Mo (Linux) ; le fichier
Windows dépasse la limite de 100 Mo par fichier de GitHub. Les archives ZIP contrôlées
(38,1 Mo et 28,5 Mo) sont servies depuis `assets/jeux/`. Chaque ZIP contient uniquement son
exécutable ; les instructions et la licence du jeu sont sur `mirroryn.html`. Au 5 décembre 2026,
la Release GitHub `mirroryn-cellule-01` existe mais ne comporte aucun asset. La fiche du jeu
reste la source de téléchargement ; le script ci-dessous vérifie et ajoute les pièces jointes
manquantes lorsqu'un téléversement GitHub aboutit.

Le script est volontairement épinglé aux deux archives vérifiées de la version 1.0. Pour une
nouvelle version, il faut d'abord vérifier les ZIP et leurs exécutables, puis mettre à jour les
empreintes et tailles `ATTENDU` dans le script, `assets/jeux/MIRRORYN-fiche.txt` et les notes.
Depuis la racine du dépôt :

```bash
python3 _maintenance/publier-release-mirroryn.py \
    --windows assets/jeux/MIRRORYN_Windows64.zip \
    --linux assets/jeux/MIRRORYN_Linux64.zip
```

Le script contrôle le CRC, le contenu, les tailles et les SHA-256 du ZIP et de l'exécutable. Il
refuse d'écraser une pièce jointe différente et vérifie chaque asset distant par son hash (ou,
si l'API ne fournit pas le hash, en téléchargeant les octets pour comparaison). Une Release
absente est créée en brouillon **uniquement si le tag existe déjà** ; elle n'est publiée qu'après
vérification des deux assets et des notes. Pour une Release déjà publiée, les pièces manquantes
sont ajoutées puis vérifiées avant toute mise à jour des notes. Le script ne déplace ni ne
recrée le tag. Les téléchargements de la page du jeu restent la source de référence ; l'ajout
des assets à la Release est une étape séparée qui dépend de l'upload GitHub.

## Publier le site

Les pages publiques sont servies depuis `main` par GitHub Pages. Pour une modification du site,
ouvrir une pull request vers `main`, attendre les contrôles automatiques et fusionner en squash.
Le dépôt supprime automatiquement la branche temporaire après la fusion ; l'historique public
n'est pas réécrit.

## Vérifier le site avant de publier

Avec Python 3.11+ et Node 22+ :

```bash
python3 -m venv .venv
.venv/bin/pip install -r _maintenance/requirements.txt -r assets/code/assistant-ia/requirements.txt
npm ci --prefix _maintenance --no-audit --no-fund
.venv/bin/python _maintenance/securiser-pages.py --check
.venv/bin/python _maintenance/test-securite.py
.venv/bin/python _maintenance/test-site.py
.venv/bin/python _maintenance/test-pages-nouvelles.py
node --test _audience/test-audience.mjs
node _maintenance/test-securite-navigateur.mjs
node _maintenance/test-interface-site.mjs
node --test _maintenance/test-navigation.mjs
git diff --check
```

Les contrôles Python vérifient les liens et ancres internes, les fichiers téléchargés, la CSP,
les métadonnées, le sitemap, les licences et les contenus des archives. Les tests Chromium
couvrent les largeurs mobiles, tablette et bureau, le menu clavier, les fiches et téléchargements,
le lecteur PDF local et sa solution de repli. La suite de vérification est configurée dans
`.github/workflows/verifier-site.yml`.

## Licences

La licence MIT du code est résumée ici et détaillée dans [`LICENSE`](LICENSE), à la racine du dépôt
(périmètre explicite). Le texte intégral joint aux guides reste `assets/pdf/LICENCE-MIT.txt`.

- **Code du site** (HTML, CSS, JavaScript) et programmes des guides « Esquive en Pixels » et « Crée ton assistant IA personnalisé — Python et Ollama » : licence MIT.
- **Texte et maquette des guides** « Esquive en Pixels » et « Crée ton assistant IA personnalisé — Python et Ollama » : © 2026 Quanthevaris, tous droits réservés.
- **Jeu FISSION ARENA** (`assets/jeux/FISSION_ARENA.py`, `FISSION_ARENA.exe`, nom, images, sons) :
  © 2026 Quanthevaris, tous droits réservés. Jeu gratuit, mais **pas sous licence MIT** : usage personnel
  libre, redistribution ou diffusion d'une version modifiée seulement avec l'accord de l'auteur.
  Conditions complètes : [`assets/jeux/LICENCE-FISSION-ARENA.txt`](assets/jeux/LICENCE-FISSION-ARENA.txt)
  et <https://quanthevaris.github.io/fission-arena.html#licence>.
- **Jeu MIRRORYN** (`MIRRORYN.exe`, `MIRRORYN.x86_64`, nom, scènes, sons, visuels) :
  © 2026 Quanthevaris, tous droits réservés. Gratuit, **pas sous licence MIT**. Le moteur Godot
  embarqué reste sous licence MIT. Conditions complètes :
  [`assets/jeux/LICENCE-MIRRORYN.txt`](assets/jeux/LICENCE-MIRRORYN.txt). La notice séparée
  du moteur et des composants Godot 4.7.2 est dans
  [`assets/jeux/LICENCES-TIERS-MIRRORYN.txt`](assets/jeux/LICENCES-TIERS-MIRRORYN.txt), avec les liens vers les fichiers amont.
- **Guide « Dans le viseur : un jeu de sniper en 20 étapes »** : texte, captures et maquette
  © 2026 Quanthevaris, tous droits réservés ; le code du jeu présenté est sous licence MIT.
  PDF : `assets/pdf/dans-le-viseur-guide.pdf`.
- **Jeux SLEEP, MY LITTLE ONE, SLEEP, MY LITTLE ONE 2 et SLEEP, MY LITTLE ONE 3** (`assets/jeux/SLEEP_MY_LITTLE_ONE.py`, `SLEEP_MY_LITTLE_ONE_2.py`, `SLEEP_MY_LITTLE_ONE_3.py`, `.exe`, nom, images, sons) :
  © 2026 Quanthevaris, tous droits réservés. Gratuit, **pas sous licence MIT**, mêmes conditions que
  FISSION ARENA. Conditions complètes :
  [`assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt`](assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE.txt),
  [`assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt`](assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-2.txt) et
  [`assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt`](assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt),
  résumées sur <https://quanthevaris.github.io/sleep-my-little-one.html#licence>,
  <https://quanthevaris.github.io/sleep-my-little-one-2.html#licence> et
  <https://quanthevaris.github.io/sleep-my-little-one-3.html#licence>. Jeux d'horreur : un avertissement
  de contenu et la notice de santé sont publiés sur chaque page et affichés au premier lancement
  (en français et en anglais pour le 2). Les trois épisodes sont aussi présentés sur
  <https://quanthevaris.github.io/sleep-my-little-one-trilogie.html>.
- **Le jeu FISSION ARENA a un fichier de conditions** : `assets/jeux/LICENCE-FISSION-ARENA.txt`,
  joint au kit de fabrication. Il est publié sur la page du jeu et dans les mentions légales.
- **Logiciels de tiers contenus dans le `.exe`** (Python, pygame, SDL…) : leurs propres licences,
  reproduites dans `assets/jeux/LICENCES-TIERS.txt`.
- **Police Inter** : SIL Open Font License (`assets/fonts/Inter-LICENSE.txt`).
- **Icônes Lucide / Feather** : notices ISC et MIT dans `LICENCES-TIERS.txt`.

Le détail fait foi dans les [mentions légales](https://quanthevaris.github.io/mentions-legales.html#propriete-intellectuelle).

## Conventions

- **Chemins absolus** (`/css/style.css`) : les pages fonctionnent aussi bien depuis
  `quanthevaris.github.io/` que depuis n'importe quelle sous-adresse.
- **Images** : toujours renseigner `width`, `height`, `alt` et `loading="lazy"`
  (sauf image du hero). Formats : JPEG, PNG et WebP avec repli quand une alternative existe ; favicons en ICO + PNG.
- **Polices et scripts** : auto-hébergés dans `assets/fonts/` et `js/`, sans chargement de script tiers.
  La requête de comptage GoatCounter est le seul appel tiers ajouté au chargement des pages.
- **Accessibilité** : lien d'évitement, focus visible, contrastes AA, `aria-current`
  sur l'onglet actif, menu mobile refermable avec Échap.

## Ajouter un jeu

Créer une page dédiée, ajouter une carte à `jeux.html`, une URL au sitemap et les fichiers dans `assets/jeux/`. Garder les licences de chaque jeu distinctes.

## Ajouter un guide

1. Déposer le PDF dans `assets/pdf/`.
2. Créer une page dédiée sur le modèle de `esquive-en-pixels.html`.
3. Ajouter une carte dans `guides.html` et, si besoin, une entrée dans `sitemap.xml`.

## Mettre à jour FISSION ARENA

1. Modifier `assets/jeux/FISSION_ARENA.py` (et son numéro `VERSION`), puis pousser sur `main`.
2. GitHub Actions teste le code, fabrique `FISSION_ARENA.exe` sous Windows, le teste, puis range
   le nouveau `.exe` et sa fiche dans `assets/jeux/` (commit automatique). Ne jamais modifier ces
   deux fichiers à la main.
3. Reporter le nouveau numéro de version et la taille du fichier dans `fission-arena.html`,
   `index.html` et `jeux.html`.
4. Si la fabrication signale une bibliothèque non décrite, compléter `assets/jeux/LICENCES-TIERS.txt`.
5. Si `_exe/LIRE-MOI.txt` ou `LICENCE-JEU.txt` change, reconstruire le kit public :
   `python3 _maintenance/construire-kit-jeu.py` (le workflow vérifie sa cohérence avec `_exe/`).

Le détail est dans [`_exe/README.md`](_exe/README.md).

## Mettre à jour SLEEP, MY LITTLE ONE

Ce jeu n'est **pas** un jeu pygame : le fichier `.py` est un lanceur qui embarque le jeu
HTML/JavaScript, l'extrait dans `%LOCALAPPDATA%\SleepMyLittleOne`, démarre un serveur local
sur `127.0.0.1` et ouvre le jeu dans le **navigateur par défaut**. Le `.exe` n'embarque que
Python + PyInstaller (pas de pygame/SDL). Le jeu affiche au premier lancement un avertissement
de contenu + la notice de santé (décret n° 96-360), mémorisé ensuite.

1. Modifier `assets/jeux/SLEEP_MY_LITTLE_ONE.py` (constantes `GAME_NAME`, `VERSION`, `EDITION`),
   puis pousser sur `main` (ou la branche de travail).
2. GitHub Actions teste le code sans écran (`SLEEP_AUTOTEST`) et la syntaxe JS, fabrique le `.exe`
   sous Windows, le teste, puis range le `.exe` et sa fiche dans `assets/jeux/` (commit automatique).
   Ne jamais modifier ces deux fichiers à la main.
3. Reporter le numéro de version et la taille du fichier dans `sleep-my-little-one.html`,
   `index.html` et `jeux.html`.
4. Si la fabrication signale une bibliothèque non décrite, compléter `assets/jeux/LICENCES-TIERS-SLEEP.txt`.
5. Si `_exe-sleep/LIRE-MOI.txt` ou `LICENCE-JEU.txt` change, reconstruire le kit public :
   `python3 _maintenance/construire-kit-sleep.py` (le workflow vérifie sa cohérence avec `_exe-sleep/`).

Le détail est dans [`_exe-sleep/README.md`](_exe-sleep/README.md).

## Mettre à jour SLEEP, MY LITTLE ONE 2

Même architecture que SLEEP, MY LITTLE ONE (lanceur stdlib + jeu HTML/JS embarqué, ouverture dans
le navigateur), avec trois différences : le jeu est **bilingue FR/EN**, le port local est **8766**
(dossier `%LOCALAPPDATA%\SleepMyLittleOne2`, options `sleep2_options`), et l'avertissement de premier
lancement est bilingue (clé `sleep2_notice_v1`).

1. Modifier `assets/jeux/SLEEP_MY_LITTLE_ONE_2.py` (constantes `GAME_NAME`, `VERSION`, `EDITION`),
   puis pousser sur `main` (ou la branche de travail).
2. GitHub Actions teste le code sans écran (`SLEEP2_AUTOTEST`) et la syntaxe JS, fabrique le `.exe`
   sous Windows, le teste, puis range le `.exe` et sa fiche dans `assets/jeux/` (commit automatique).
   Ne jamais modifier ces deux fichiers à la main.
3. Reporter le numéro de version et la taille du fichier dans `sleep-my-little-one-2.html`,
   `index.html` et `jeux.html`.
4. Si la fabrication signale une bibliothèque non décrite, compléter `assets/jeux/LICENCES-TIERS-SLEEP-2.txt`.
5. Si `_exe-sleep2/LIRE-MOI.txt` ou `LICENCE-JEU.txt` change, reconstruire le kit public :
   `python3 _maintenance/construire-kit-sleep2.py` (le workflow vérifie sa cohérence avec `_exe-sleep2/`).

Le détail est dans [`_exe-sleep2/README.md`](_exe-sleep2/README.md).

## Mettre à jour SLEEP, MY LITTLE ONE 3

Même architecture que les deux épisodes précédents (lanceur stdlib + jeu HTML/JS embarqué,
ouverture dans le navigateur), avec le port local **8767** (dossier
`%LOCALAPPDATA%\SleepMyLittleOne3`). Le jeu enregistre sa progression et ses éléments débloqués dans
`localStorage` (`sml3_settings`, `sml3_persist`, `sml3_save`, `sml3_notice_v1`). L'avertissement de
contenu et la notice de santé s'affichent au premier lancement ; les images du jeu sont générées par IA.

1. Modifier `assets/jeux/SLEEP_MY_LITTLE_ONE_3.py` (constantes `GAME_NAME`, `VERSION`, `EDITION`),
   puis pousser sur `main` (ou la branche de travail).
2. GitHub Actions teste le code sans écran (`SLEEP3_AUTOTEST`) et la syntaxe JS, fabrique le `.exe`
   sous Windows, le teste, puis range le `.exe` et sa fiche dans `assets/jeux/` (commit automatique).
   Ne jamais modifier ces deux fichiers à la main.
3. Reporter le numéro de version et la taille du fichier dans `sleep-my-little-one-3.html`,
   `index.html` et `jeux.html`.
4. Si la fabrication signale une bibliothèque non décrite, compléter `assets/jeux/LICENCES-TIERS-SLEEP-3.txt`.
5. Si `_exe-sleep3/LIRE-MOI.txt` ou `LICENCE-JEU.txt` change, reconstruire le kit public :
   `python3 _maintenance/construire-kit-sleep3.py` (le workflow vérifie sa cohérence avec `_exe-sleep3/`).

Le détail est dans [`_exe-sleep3/README.md`](_exe-sleep3/README.md).

## Développement local

```bash
python3 -m http.server 8000
# puis ouvrir http://localhost:8000
```

## Mesure d'audience

`js/audience.js` est chargé par les pages du site (hors guide HTML imprimable) et configuré pour
`https://quanthevaris.goatcounter.com/count`. Il ne lit ni n'écrit de stockage navigateur,
respecte Do Not Track et Global Privacy Control, ignore les aperçus/localhost/iframes et ne
transmet que le chemin canonique des pages connues. Les chiffres sont des estimations de visites,
pas un nombre exact de personnes. Les pages IA restent exclues de la liste des chemins comptés.
La promesse est « sans cookie ni profil individuel », pas « zéro donnée traitée ».

Le compte est réglé au minimum (Sessions uniquement, conservation 365 jours, tableau privé).
La politique publique décrit ce traitement ; le mode d'emploi et l'analyse sont dans
[`_audience/ACTIVATION.md`](_audience/ACTIVATION.md) et
[`_audience/ANALYSE-CONFIDENTIALITE.md`](_audience/ANALYSE-CONFIDENTIALITE.md).
Pour désactiver, remettre `CONFIG.endpoint` à `""` et restaurer les textes sans audience avant
de déployer. Tests sans dépendance ni envoi réel : `node --test _audience/test-audience.mjs`.

## Illustration de l’accueil

Le hero utilise `assets/img/code-to-play-hero.webp` (environ 51 Ko), avec repli JPEG.
Cette illustration d’ambiance 3D générée par IA est affichée seule, sans titre ni légende.
Son texte alternatif précise qu’il ne s’agit pas d’une capture du jeu, qui reste en 2D.
Les véritables aperçus d’Esquive en Pixels sont
conservés dans les cartes et sur la page du guide. Aucun script tiers n’est ajouté.

## Assistant IA — édition locale 2.0

Le parcours GitHub Models est remplacé par **Flask + API native Ollama + modèle local
`llama3.2:1b`**. GitHub sert au versionnement, aux tests et à une démo ELIZA statique,
pas à l’hébergement d’un assistant public. Aucun jeton ni service de conversation
Quanthevaris n’est utilisé. ELIZA fonctionne indépendamment du modèle.

- Source éditoriale : `_maintenance/guide-ia/contenu.md`, template et style voisins.
- Sources réellement livrées : `assets/code/assistant-ia/` ; kit téléchargeable
  `assets/code/assistant-ia-kit.zip` (sans environnement, cache, modèle ni logiciel tiers).
- `guide-assistant-ia.html` est généré avec les listings de ces mêmes fichiers.
- Les mentions légales sont dans la section `mentions` de la source éditoriale.
  L’export joint automatiquement `assets/pdf/LICENCE-MIT.txt` au PDF, comme pour le guide Pygame.
- Les deux PDF sont identiques ; `assets/pdf/assistant-ia-version.json` fournit le
  nombre de pages, les tailles et les empreintes PDF/ZIP. Ne pas les modifier à la main.
- Tests du programme et du navigateur avec **moteur simulé**, pas une inférence réelle.
  Le modèle, ses performances et la qualité des réponses doivent être essayés sur le
  matériel du lecteur. `verifier_installation.py` dans le kit effectue ce vrai test.

### Régénérer le guide (maintenance, pas installation du lecteur)

Python 3.11+, Node 22+ et Linux pour le Chromium embarqué ; sur un autre système,
définir `CHROME_EXECUTABLE` vers une installation Chrome/Chromium compatible.

```bash
python3 -m venv .venv
.venv/bin/pip install -r _maintenance/requirements.txt
npm ci --prefix _maintenance
.venv/bin/python _maintenance/generer-guide-ia.py
node _maintenance/exporter-guide-ia.mjs
.venv/bin/python _maintenance/synchroniser-ia.py
```

Les outils Node sont dans `_maintenance/`, sans impact sur le site statique.
L’ancien script d’estampillage d’archive est retiré : il ne faut pas le réappliquer
à la nouvelle édition. Le workflow PDF ne télécharge aucun poids de modèle.

### Vérifier

```bash
python3 _maintenance/test-site.py
python3 _maintenance/securiser-pages.py --check
python3 _maintenance/test-securite.py
node _maintenance/test-securite-navigateur.mjs
node --test _audience/test-audience.mjs
.venv/bin/pip install -r assets/code/assistant-ia/requirements.txt
.venv/bin/python -m unittest discover -s assets/code/assistant-ia -v
.venv/bin/python _maintenance/test-livraison-ia.py
.venv/bin/python _maintenance/test-editorial.py
# Site statique : affichage responsive et téléchargements PDF :
node _maintenance/test-interface-site.mjs
# Test HTTP et navigateur avec un faux moteur, nécessite les outils npm ci-dessus :
.venv/bin/python _maintenance/test-parcours-ia.py
# Mettre à jour les miniatures après une modification de l’interface (Linux + polices DejaVu) :
.venv/bin/python _maintenance/miniatures-ia.py
node --check js/audience.js
node --check js/script.js
node --check js/impression-guide.js
git diff --check
```

Le workflow `.github/workflows/verifier-site.yml` lance les vérifications Python, les tests
statiques, l’audience, les parcours de navigation et le contrôle CSP Chromium sur les pull
requests et les publications pertinentes, sans télécharger de modèle. Les tests de génération
des miniatures et le parcours de l’assistant avec moteur simulé restent des commandes locales.

Les commandes de validation **avec un vrai modèle**, les étapes restantes de l’éditeur
et les précautions de publication figurent dans
[`_maintenance/POUR-TOI-ETAPES.md`](_maintenance/POUR-TOI-ETAPES.md).
Le suivi de l’audit, y compris les vérifications privées de GoatCounter encore à faire,
est dans [`_maintenance/SUIVI-AUDIT.md`](_maintenance/SUIVI-AUDIT.md).

## Relecture du guide Esquive en Pixels

Le dépôt ne contient pas la source de mise en page du premier guide. Les retouches
sont donc appliquées au PDF original conservé dans Git, sans rasteriser les pages
ni modifier les deux pages de code complet (empreintes contrôlées).

- `_maintenance/guide-jeu/retouches.json` : passages à remplacer et nouveaux textes.
- `_maintenance/guide-jeu/mentions.txt` : texte de la dernière page.
- `_maintenance/relire-guide-jeu.py` : application des retouches, liens et licence jointe.

```bash
.venv/bin/python _maintenance/relire-guide-jeu.py
.venv/bin/python _maintenance/synchroniser-ia.py
.venv/bin/python _maintenance/test-editorial.py
```

Le script repart toujours du même original, pas du PDF déjà modifié. Il nécessite
l’objet Git indiqué dans le script (commit `4fe4e50e2b37a8c2d20f136fde23c8194b124520`).
Avec un clone sans cet historique, fournir une copie de cet original via `--source chemin.pdf`.
Le fichier livré reste `assets/pdf/esquive-en-pixels-guide.pdf`. La synchronisation
met à jour les tailles et les liens versionnés des deux guides. Ces outils et leurs
dépendances ne sont pas nécessaires pour lire les guides ou lancer leurs projets.

## Sécurité et maintenance

Le bilan des protections appliquées, des contrôles et des réglages privés restant
à vérifier est dans [`_maintenance/SECURISATION.md`](_maintenance/SECURISATION.md).
Après modification d’un HTML ou d’un bloc JSON-LD, lancer
`python3 _maintenance/securiser-pages.py` pour actualiser sa CSP ; les générateurs
du guide le font automatiquement. Le fichier Google de validation ne doit pas être modifié.

Les workflows du dépôt utilisent des actions épinglées à des SHA complets. Le job
de compilation du jeu ne possède plus de droit d’écriture ; un job séparé publie
l’artefact sans l’exécuter. Le workflow **Auditer les dépendances** contrôle
hebdomadairement les paquets Python de maintenance/du kit IA et les outils npm,
sans créer de branche. Réviser régulièrement les résultats dans l’onglet Actions.
Ces protections ne remplacent pas la double authentification ni le contrôle des accès GitHub.

## Visibilité

Aucun lien vers le dépôt depuis les pages publiques. Ne pas rendre ce dépôt privé sans vérifier la compatibilité de GitHub Pages avec l’abonnement : cela peut interrompre le site. Les mentions de l’hébergeur et les attributions des composants tiers restent nécessaires.

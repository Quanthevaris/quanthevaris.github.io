# Transformer `SLEEP_MY_LITTLE_ONE_3.py` en `SLEEP_MY_LITTLE_ONE_3.exe`

Kit de fabrication du quatrième jeu du site, **SLEEP, MY LITTLE ONE 3**. Il est séparé des kits
de FISSION ARENA (`_exe/`) et de SLEEP, MY LITTLE ONE (`_exe-sleep/`) pour que chaque jeu garde sa licence, ses tests et son icône.
Ce dossier `_exe-sleep2/` n'est pas publié sur le site (GitHub Pages ignore les dossiers
dont le nom commence par `_`).

**Architecture du jeu :** ce n'est pas un jeu pygame. Le fichier `.py` est un lanceur qui
embarque le jeu HTML/JavaScript (compressé), l'extrait dans `%LOCALAPPDATA%\SleepMyLittleOne3`,
démarre un petit serveur local sur `127.0.0.1` et ouvre le jeu dans le **navigateur par défaut**.
Le `.exe` est donc léger et n'embarque que Python + PyInstaller (pas de pygame/SDL).

| Fichier | Rôle |
|---|---|
| `construire_exe.bat` | À double-cliquer sous Windows : installe PyInstaller si besoin, fabrique le `.exe`, le teste. |
| `fabriquer_exe.py` | Le script qui fait le travail (utilisé par le `.bat` **et** par GitHub). |
| `sleep-my-little-one-3.ico` | Icône du `.exe` (optionnelle : absente, icône par défaut). |
| `LIRE-MOI.txt` | Notice du kit ZIP : conditions du jeu, licences et versions utilisées pour la publication. |
| `LICENCE-JEU.txt` | Copie de `assets/jeux/LICENCE-SLEEP-MY-LITTLE-ONE-3.txt`, jointe au kit ZIP. |

Le code du jeu et le `.exe` publiés sont dans [`assets/jeux/`](../assets/jeux/).
Le workflow [`.github/workflows/sleep-my-little-one-3-exe.yml`](../.github/workflows/sleep-my-little-one-3-exe.yml)
fabrique et teste le `.exe` automatiquement.

---

## Méthode 1 — automatique, rien à installer (recommandée)

GitHub fabrique le `.exe` sur une vraie machine Windows et le teste avec un jeton en lecture
seule. Un job distinct, sans installation de dépendances ni exécution du jeu, télécharge
l'artefact de la même exécution puis le range sur le site. Seul ce job de publication a des
droits d'écriture. Les actions du workflow sont épinglées à des SHA complets.

1. Sur GitHub, ouvre le dossier `assets/jeux/`.
2. **Add file → Upload files**, dépose `SLEEP_MY_LITTLE_ONE_3.py`, puis **Commit changes**.
3. Attends environ 5 minutes. Onglet **Actions** → « SLEEP, MY LITTLE ONE 3 - fabriquer le .exe » :
   - coche verte : le nouveau `SLEEP_MY_LITTLE_ONE_3.exe` et sa fiche ont été rangés dans `assets/jeux/` ;
   - croix rouge : rien n'a été publié. Ouvre l'exécution pour lire le message d'erreur.

Pour relancer sans rien modifier : onglet **Actions** → ce workflow → **Run workflow**.
Si le message du commit contient `[test]`, GitHub fabrique et teste mais ne range pas le `.exe`.

## Méthode 2 — sur ton PC Windows

1. Copie les fichiers de ce dossier à côté de ton `SLEEP_MY_LITTLE_ONE_3.py`.
2. Double-clique sur **`construire_exe.bat`**.
3. `SLEEP_MY_LITTLE_ONE_3.exe` apparaît à côté du `.py`, avec sa fiche.

Il faut seulement Python ([python.org](https://www.python.org/downloads/), case « Add python.exe
to PATH » cochée). Le `.bat` installe PyInstaller s'il manque. Aucune bibliothèque de jeu n'est requise.

## Méthode 3 — à la main

```bat
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --noupx --name SLEEP_MY_LITTLE_ONE_3 SLEEP_MY_LITTLE_ONE_3.py
```

`fabriquer_exe.py` lance cette commande, y ajoute les informations de version Windows et fait les tests.

---

## Test automatique (sans écran)

Le lanceur gère la variable d'environnement `SLEEP3_AUTOTEST`. Quand elle pointe vers un
chemin de fichier, le lanceur :

1. extrait le jeu et démarre le serveur local ;
2. interroge `http://127.0.0.1:<port>/game.html` ;
3. vérifie : statut 200, canvas présent, avertissement de contenu + notice de santé présents,
   taille suffisante, aucune URL externe ;
4. écrit un rapport JSON (`ok`, `frozen`, `python`, `version`, `port`, `port_stable`, …) et se ferme.

Le script de fabrication lance ce test sur le code **puis** sur le `.exe` obtenu, dans un
profil utilisateur vide et isolé. Aucun navigateur ni fenêtre n'est ouvert pendant le test.

## Bon à savoir

- **Ouverture dans le navigateur** : le `.exe` ouvre le jeu dans le navigateur par défaut.
  Une petite fenêtre Windows (« SLEEP, MY LITTLE ONE 3 ») reste ouverte pour maintenir le
  serveur local ; clique sur OK pour quitter. Le jeu se joue en plein écran avec F11.
- **Port local stable** : le lanceur essaie le port 8767 pour garder une origine stable
  (les options `localStorage` sont alors conservées d'un lancement à l'autre). Si le port
  est pris, il prend un port libre et les options peuvent ne pas persister.
- **Windows affiche un avertissement au premier lancement** (fichier non signé). C'est normal
  pour un jeu amateur gratuit. La page du jeu donne l'empreinte SHA-256 du fichier.
- **Un antivirus peut se tromper** sur un `.exe` PyInstaller. Ne pas utiliser UPX réduit ce
  risque ; fournir le code `.py` permet à chacun de vérifier.
- **Un `.exe` Windows ne se fabrique que sous Windows** (d'où la méthode 1). Le fichier obtenu
  fonctionne sur Windows 10 et 11 en 64 bits.
- **Avertissements de contenu et de santé** : le jeu affiche au premier lancement un écran
  d'avertissement (contenu horreur + notice épilepsie du décret n° 96-360), mémorisé ensuite.
  Ne pas reformuler le texte officiel de mise en garde sur l'épilepsie.
- **Python est sous PSF License, PyInstaller sous GPL avec exception pour le bootloader.**
  Conserver `assets/jeux/LICENCES-TIERS-SLEEP-3.txt`, l'offre écrite de fourniture des sources
  et les moyens de l'honorer pendant trois ans après la dernière mise à disposition du `.exe`.

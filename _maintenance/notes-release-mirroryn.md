# MIRRORYN — Cellule 01 · version 1.0

Prototype autonome publié le 4 décembre 2026. Explore un laboratoire de nuit, extrais trois fragments, brise le bouclier et élimine les Veilleurs en visant leur reflet. Cette cellule n'est pas encore une campagne complète : le Veilleur ne poursuit pas le joueur et une seule arme, PULSE, est disponible.

Le catalogue officiel présente MIRRORYN et mène aux téléchargements : <https://quanthevaris.github.io/jeux.html>.

## Archives

Les téléchargements directs de la page officielle sont la source de référence. Si les assets manquent sous cette Release, passe par le catalogue ci-dessus. Toute archive jointe à cette Release doit être une copie identique (nom, taille et SHA-256) du fichier indiqué ci-dessous. Chaque ZIP contient **uniquement l'exécutable** ; les instructions d'installation sont sur la page du jeu.

| Plateforme | Archive | Taille | Contenu |
| --- | --- | ---: | --- |
| Windows 10 / 11 · 64 bits (x86-64) | `MIRRORYN_Windows64.zip` | 38 103 774 octets | `MIRRORYN.exe` (109 426 960 octets) |
| Linux · 64 bits (x86-64) | `MIRRORYN_Linux64.zip` | 28 528 104 octets | `MIRRORYN.x86_64` (73 772 608 octets) |

### SHA-256

```text
27d92e629c4b37189219d530e46da4e714c93f6bcc801b49ad71ab87f9ecbf5b  MIRRORYN_Windows64.zip
aa82a400ad3dc45db331450d45659dd20fcd937965fcad2cf2cf51215f6e8943  MIRRORYN.exe (dans le ZIP Windows)
a5d882143aa1b2ca647985e59d27d4d0d1fcdecf28f25fb17ddba79332354fc4  MIRRORYN_Linux64.zip
8bfc1847269c020b1bb2db1f7e848392cc0a73cbe8e77062c3c93e8bbc4e1f2e  MIRRORYN.x86_64 (dans le ZIP Linux)
```

Windows : `Get-FileHash .\\MIRRORYN_Windows64.zip -Algorithm SHA256` (PowerShell). Linux/macOS : `shasum -a 256 MIRRORYN_Linux64.zip`.

## Lancement et compatibilité

- **Windows :** extrais l'archive et lance `MIRRORYN.exe`. Le fichier n'est pas signé numériquement ; SmartScreen peut afficher un avertissement. Vérifie son empreinte avant de décider de le lancer.
- **Linux :** extrais l'archive, puis exécute `chmod +x MIRRORYN.x86_64` et `./MIRRORYN.x86_64` dans le dossier extrait.
- Le moteur Godot 4.7.2 stable, renderer Compatibility / OpenGL, est intégré. Aucun projet ou éditeur Godot séparé n'est requis.

Les deux versions sont prévues pour les systèmes 64 bits indiqués dans leurs noms. La compatibilité avec chaque configuration matérielle n'est pas garantie. Les archives ne contiennent ni `LISEZMOI.txt` ni fichier de licence ; les instructions et la licence du jeu sont publiées sur la page officielle.

## Conditions d'utilisation

Le jeu est gratuit mais n'est pas sous licence MIT. Copyright © 2026 Quanthevaris, tous droits réservés. Le moteur Godot et les composants tiers conservent leurs propres licences. La licence du jeu est ici : <https://quanthevaris.github.io/assets/jeux/LICENCE-MIRRORYN.txt>. Les notices amont Godot 4.7.2 sont disponibles dans le dépôt officiel : <https://github.com/godotengine/godot/blob/4.7.2-stable/COPYRIGHT.txt> et <https://github.com/godotengine/godot/blob/4.7.2-stable/LICENSE.txt>. Ces notices ne constituent pas une nomenclature des modules compilés dans les exécutables.

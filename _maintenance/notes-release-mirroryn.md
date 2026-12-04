MIRRORYN — Cellule 01 (prototype publié)

Un laboratoire de nuit, un grand miroir, et des Veilleurs que tu ne verras jamais en face :
l'ennemi n'existe que dans le reflet.

## Ce que contient cette version

- Un niveau autonome et chronométré : trois fragments de données à extraire, un bouclier
  de confinement à briser, trois Veilleurs à éliminer par tirs renvoyés par les miroirs.
- Record du meilleur temps conservé sur l'ordinateur.
- Français, clavier et souris, hors ligne, sans compte.

Il s'agit d'un prototype : le Veilleur ne poursuit pas encore le joueur et n'attaque pas,
et une seule arme (PULSE) est fournie. La page du jeu décrit précisément cet état :

  https://quanthevaris.github.io/mirroryn.html

## Fichiers

| Plateforme | Fichier | Taille | Contenu |
| --- | --- | --- | --- |
| Windows 10/11, 64 bits | MIRRORYN_Windows64.zip | 38 105 379 octets | MIRRORYN.exe (109 426 960 octets), LISEZMOI.txt |
| Linux, 64 bits | MIRRORYN_Linux64.zip | 28 529 746 octets | MIRRORYN.x86_64 (73 772 608 octets), LISEZMOI.txt |

### Empreintes SHA-256

```
fe13424cc90307f4266492627567453bb434aa40ca6ce8644bba166436a4d3c6  MIRRORYN_Windows64.zip
aa82a400ad3dc45db331450d45659dd20fcd937965fcad2cf2cf51215f6e8943  MIRRORYN.exe (dans l'archive)
e6f8cfcd98666c908e08070cbec61fc922619700845e3a69f0c1b2445f335600  MIRRORYN_Linux64.zip
8bfc1847269c020b1bb2db1f7e848392cc0a73cbe8e77062c3c93e8bbc4e1f2e  MIRRORYN.x86_64 (dans l'archive)
```

Sur Windows : `Get-FileHash .\MIRRORYN_Windows64.zip -Algorithm SHA256`
Sur macOS ou Linux : `shasum -a 256 MIRRORYN_Linux64.zip`

## Lancement

**Windows.** Décompresse l'archive entière dans un dossier, puis lance `MIRRORYN.exe`.
Le fichier n'est pas signé numériquement : SmartScreen peut demander une confirmation
(« Informations complémentaires », puis « Exécuter quand même »).

**Linux.** Décompresse l'archive, puis dans un terminal :

```
chmod +x MIRRORYN.x86_64
./MIRRORYN.x86_64
```

Le moteur Godot 4.7.2 (renderer Compatibility / OpenGL) est intégré : aucun projet Godot
n'est nécessaire pour jouer.

## Conditions d'utilisation

Le jeu est gratuit, mais ce n'est pas un logiciel libre et il n'est pas sous licence MIT.
Copyright (c) 2026 Quanthevaris. Tous droits réservés.

Le texte complet est joint au dépôt du site : `assets/jeux/LICENCE-MIRRORYN.txt`, et
résumé sur la page du jeu, section « Licence et conditions ».

Le moteur Godot embarqué est diffusé sous licence MIT ; les composants d'exécution
conservent leurs propres licences.

## Signaler un problème

Écris à contact.quanthevaris@gmail.com en précisant la version (Windows ou Linux), la
taille du fichier téléchargé et, si possible, la sortie d'erreur.

#!/usr/bin/env python3
"""Publie les versions téléchargeables de MIRRORYN sur GitHub Releases.

Pourquoi ce script : les exécutables de MIRRORYN pèsent 73 et 109 Mo, au-delà
de la limite de 100 Mo par fichier de GitHub et bien au-delà de ce qui a sa
place dans un dépôt de pages. Ils sont donc publiés en pièces jointes d'une
version GitHub, et la page du jeu pointe vers ces pièces jointes.

Usage (une seule fois, depuis une machine connectée avec `gh`) :

    python3 _maintenance/publier-release-mirroryn.py \
        --windows MIRRORYN_Windows64.zip --linux MIRRORYN_Linux64.zip

Le tag est « mirroryn-cellule-01 » : c'est celui qu'utilisent les liens de la
page mirroryn.html. Le script vérifie les empreintes des fichiers fournis,
refuse d'écraser une version existante et rappelle les valeurs à contrôler
après l'envoi.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = 'mirroryn-cellule-01'
DEPOT = 'Quanthevaris/quanthevaris.github.io'

# Empreintes des fichiers publiés, mesurées le 4 décembre 2026.
ATTENDU = {
    'MIRRORYN_Windows64.zip': ('fe13424cc90307f4266492627567453bb434aa40ca6ce8644bba166436a4d3c6',
                               38_105_379),
    'MIRRORYN_Linux64.zip': ('e6f8cfcd98666c908e08070cbec61fc922619700845e3a69f0c1b2445f335600',
                             28_529_746),
}


def empreinte(chemin):
    h = hashlib.sha256()
    with open(chemin, 'rb') as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def verifier(chemins):
    for chemin in chemins:
        nom = chemin.name
        if nom not in ATTENDU:
            sys.exit(f'Fichier inattendu : {nom}. Attendu : {", ".join(ATTENDU)}.')
        attendu, taille = ATTENDU[nom]
        taille_reelle = chemin.stat().st_size
        if taille_reelle != taille:
            sys.exit(f'{nom} : {taille_reelle} octets au lieu de {taille}. '
                     'Ne publie pas un fichier différent de celui décrit sur le site.')
        reelle = empreinte(chemin)
        if reelle != attendu:
            sys.exit(f'{nom} : empreinte {reelle} différente de {attendu}.')
        print(f'  {nom} : {taille_reelle} octets, SHA-256 vérifié.')


def gh(*arguments, capture=True):
    resultat = subprocess.run(['gh', *arguments], cwd=ROOT, text=True,
                              capture_output=capture)
    if resultat.returncode != 0:
        sys.exit(f'gh {" ".join(arguments)} a échoué : {resultat.stderr.strip()}')
    return resultat.stdout


def etat_release():
    """Renvoie la liste des pièces jointes déjà en ligne, ou None si la version n'existe pas.

    Une version peut exister sans ses pièces jointes : l'envoi des fichiers se fait sur
    un autre hôte que la création de la version, et il peut échouer seul. Dans ce cas le
    script doit pouvoir reprendre l'envoi sans recréer la version.
    """
    resultat = subprocess.run(['gh', 'release', 'view', TAG, '--repo', DEPOT,
                               '--json', 'assets'],
                              cwd=ROOT, text=True, capture_output=True)
    if resultat.returncode != 0:
        return None
    return [actif['name'] for actif in json.loads(resultat.stdout)['assets']]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--windows', type=Path, required=True,
                        help='archive MIRRORYN_Windows64.zip')
    parser.add_argument('--linux', type=Path, required=True,
                        help='archive MIRRORYN_Linux64.zip')
    parser.add_argument('--notes', type=Path,
                        default=ROOT / '_maintenance' / 'notes-release-mirroryn.md')
    options = parser.parse_args()

    for chemin in (options.windows, options.linux):
        if not chemin.is_file():
            sys.exit(f'Fichier introuvable : {chemin}')
    print('Vérification des fichiers…')
    verifier([options.windows, options.linux])

    attendus = {options.windows.name, options.linux.name}
    deja_en_ligne = etat_release()

    if deja_en_ligne is None:
        notes = options.notes.read_text(encoding='utf-8')
        gh('release', 'create', TAG,
           '--repo', DEPOT,
           '--title', 'MIRRORYN — Cellule 01',
           '--notes-file', str(options.notes))
    elif attendus <= set(deja_en_ligne):
        sys.exit(f'La version {TAG} est déjà complète ({", ".join(sorted(attendus))}). '
                 'Rien à faire : une version publiée ne se modifie pas sans changer de nom, '
                 'sinon les empreintes affichées sur le site ne correspondraient plus.')
    else:
        manquants = sorted(attendus - set(deja_en_ligne))
        print(f'La version {TAG} existe sans être complète ; reprise de l’envoi de : '
              + ', '.join(manquants))

    for chemin in (options.windows, options.linux):
        if chemin.name in (deja_en_ligne or ()):
            print(f'{chemin.name} est déjà en ligne, envoi ignoré.')
            continue
        print(f'Envoi de {chemin.name} ({chemin.stat().st_size / 1_000_000:.1f} Mo)…')
        gh('release', 'upload', TAG, str(chemin), '--repo', DEPOT, '--clobber')

    sortie = gh('release', 'view', TAG, '--repo', DEPOT, '--json', 'assets,url')
    donnees = json.loads(sortie)
    print('\nVersion publiée :', donnees['url'])
    for actif in donnees['assets']:
        print(f"  {actif['name']} — {actif['size']} octets")
    print('\nContrôle final : ouvre dans un navigateur les deux adresses de')
    print('téléchargement de mirroryn.html et vérifie que les fichiers arrivent bien.')


if __name__ == '__main__':
    main()

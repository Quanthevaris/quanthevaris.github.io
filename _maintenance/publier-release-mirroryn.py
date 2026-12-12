#!/usr/bin/env python3
"""Publie et vérifie les archives de MIRRORYN sur GitHub Releases.

Les ZIP restent aussi servis par le site. La Release fournit un miroir stable,
sans réécrire le tag et sans stocker les exécutables décompressés dans Git.

Depuis la racine du dépôt :

    python3 _maintenance/publier-release-mirroryn.py \
        --windows assets/jeux/MIRRORYN_Windows64.zip \
        --linux assets/jeux/MIRRORYN_Linux64.zip

Le script est épinglé aux archives vérifiées de la v1.0. Il contrôle les ZIP, leur
contenu et leurs empreintes, envoie les pièces jointes manquantes et compare les
assets distants. Si la Release manque mais que le tag existe, il crée un brouillon
et ne le publie qu'après vérification des deux assets et des notes. Une pièce
jointe différente n'est jamais écrasée.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
TAG = 'mirroryn-cellule-01'
DEPOT = 'Quanthevaris/quanthevaris.github.io'

# Valeurs vérifiées dans assets/jeux/MIRRORYN-fiche.txt.
ATTENDU = {
    'MIRRORYN_Windows64.zip': {
        'sha256': '27d92e629c4b37189219d530e46da4e714c93f6bcc801b49ad71ab87f9ecbf5b',
        'size': 38_103_774,
        'member': 'MIRRORYN.exe',
        'member_size': 109_426_960,
        'member_sha256': 'aa82a400ad3dc45db331450d45659dd20fcd937965fcad2cf2cf51215f6e8943',
    },
    'MIRRORYN_Linux64.zip': {
        'sha256': 'a5d882143aa1b2ca647985e59d27d4d0d1fcdecf28f25fb17ddba79332354fc4',
        'size': 28_528_104,
        'member': 'MIRRORYN.x86_64',
        'member_size': 73_772_608,
        'member_sha256': '8bfc1847269c020b1bb2db1f7e848392cc0a73cbe8e77062c3c93e8bbc4e1f2e',
    },
}


def empreinte(chemin):
    h = hashlib.sha256()
    with open(chemin, 'rb') as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def empreinte_membre(archive, nom):
    h = hashlib.sha256()
    with archive.open(nom) as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def verifier_archive(chemin):
    attendu = ATTENDU[chemin.name]
    if chemin.stat().st_size != attendu['size']:
        raise ValueError(f"{chemin.name} : taille {chemin.stat().st_size}, attendue {attendu['size']}.")
    digest = empreinte(chemin)
    if digest != attendu['sha256']:
        raise ValueError(f"{chemin.name} : SHA-256 {digest}, attendu {attendu['sha256']}.")
    try:
        with ZipFile(chemin) as archive:
            noms = archive.namelist()
            if noms != [attendu['member']]:
                raise ValueError(f'{chemin.name} : contenu inattendu {noms!r}; seul {attendu["member"]} est attendu.')
            if archive.testzip() is not None:
                raise ValueError(f'{chemin.name} : CRC ZIP invalide.')
            info = archive.getinfo(attendu['member'])
            if info.file_size != attendu['member_size']:
                raise ValueError(f'{attendu["member"]} : taille décompressée inattendue ({info.file_size}).')
            digest_membre = empreinte_membre(archive, attendu['member'])
            if digest_membre != attendu['member_sha256']:
                raise ValueError(f'{attendu["member"]} : SHA-256 {digest_membre}, attendu {attendu["member_sha256"]}.')
    except BadZipFile as exc:
        raise ValueError(f'{chemin.name} : archive ZIP invalide.') from exc
    print(f"  {chemin.name} : {attendu['size']:,} octets, ZIP et SHA-256 vérifiés.")


def gh(*arguments, capture=True):
    resultat = subprocess.run(['gh', *arguments], cwd=ROOT, text=True,
                              capture_output=capture)
    if resultat.returncode != 0:
        detail = resultat.stderr.strip() if capture and resultat.stderr else ''
        raise RuntimeError(f'gh {" ".join(arguments)} a échoué. {detail}'.strip())
    return resultat.stdout if capture else ''


def lire_release():
    commande = ['gh', 'release', 'view', TAG, '--repo', DEPOT,
                '--json', 'assets,body,isDraft,url']
    resultat = subprocess.run(commande, cwd=ROOT, text=True, capture_output=True)
    if resultat.returncode == 0:
        return json.loads(resultat.stdout)
    message = (resultat.stderr or '').lower()
    if 'release not found' in message or 'could not find the release' in message:
        return None
    raise RuntimeError(f'Impossible de lire la Release {TAG} : {resultat.stderr.strip()}')


def verifier_piece_jointe(actif, chemin):
    attendu = ATTENDU[chemin.name]
    if actif['size'] != attendu['size']:
        raise ValueError(f"La Release contient {chemin.name} ({actif['size']} octets), "
                         f"mais le fichier local en fait {attendu['size']}. Aucun écrasement automatique.")
    digest = actif.get('digest')
    if digest:
        digest = digest.removeprefix('sha256:')
        if digest != attendu['sha256']:
            raise ValueError(f"SHA-256 distant différent pour {chemin.name} ({digest}). Aucun écrasement automatique.")
        print(f'  {chemin.name} : taille et SHA-256 distants vérifiés.')
        return

    # Anciennes réponses de l'API GitHub ne donnent pas toujours le champ digest.
    # Dans ce cas, comparer les octets réellement téléchargés plutôt que le seul nom.
    with tempfile.TemporaryDirectory(prefix='mirroryn-release-') as dossier:
        gh('release', 'download', TAG, '--repo', DEPOT,
           '--pattern', chemin.name, '--dir', dossier)
        distant = Path(dossier) / chemin.name
        if not distant.is_file() or distant.stat().st_size != attendu['size']:
            raise ValueError(f'La pièce jointe {chemin.name} ne peut pas être vérifiée après téléchargement.')
        digest_distant = empreinte(distant)
        if digest_distant != attendu['sha256']:
            raise ValueError(f"SHA-256 téléchargé différent pour {chemin.name} ({digest_distant}). "
                             'Aucun écrasement automatique.')
        print(f'  {chemin.name} : octets distants téléchargés et SHA-256 vérifiés.')


def verifier_notes(corps, chemin):
    """Refuse des notes qui ne décrivent pas le hash, la taille et le contenu vérifiés."""
    attendu = ATTENDU[chemin.name]
    lignes_archive = [
        ''.join(ligne.split())
        for ligne in corps.splitlines()
        if ligne.lstrip().startswith('|') and f'`{chemin.name}`' in ligne
    ]
    if attendu['sha256'] not in corps or not any(
        str(attendu['size']) in ligne for ligne in lignes_archive
    ):
        raise ValueError(f'Les notes ne décrivent pas le hash et la taille de {chemin.name}.')
    corps_normalise = ' '.join(corps.split()).lower().replace('’', "'")
    if "uniquement l'exécutable" not in corps_normalise:
        raise ValueError('Les notes doivent préciser que les ZIP contiennent uniquement les exécutables.')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--windows', type=Path, required=True,
                        help='assets/jeux/MIRRORYN_Windows64.zip')
    parser.add_argument('--linux', type=Path, required=True,
                        help='assets/jeux/MIRRORYN_Linux64.zip')
    parser.add_argument('--notes', type=Path,
                        default=ROOT / '_maintenance' / 'notes-release-mirroryn.md')
    options = parser.parse_args()

    chemins = [options.windows, options.linux]
    chemins = [p if p.is_absolute() else ROOT / p for p in chemins]
    notes = options.notes if options.notes.is_absolute() else ROOT / options.notes
    if {p.name for p in chemins} != set(ATTENDU):
        parser.error('Fournis exactement MIRRORYN_Windows64.zip et MIRRORYN_Linux64.zip, dans le bon ordre.')
    if chemins[0].name != 'MIRRORYN_Windows64.zip' or chemins[1].name != 'MIRRORYN_Linux64.zip':
        parser.error('--windows doit désigner MIRRORYN_Windows64.zip et --linux MIRRORYN_Linux64.zip.')
    for chemin in chemins:
        if not chemin.is_file():
            parser.error(f'Fichier introuvable : {chemin}')
    if not notes.is_file():
        parser.error(f'Notes introuvables : {notes}')

    try:
        print('Vérification des fichiers locaux…')
        for chemin in chemins:
            verifier_archive(chemin)

        corps_attendu = notes.read_text(encoding='utf-8')
        for chemin in chemins:
            verifier_notes(corps_attendu, chemin)

        release = lire_release()
        if release is None:
            print(f'Création du brouillon de la Release {TAG}…')
            gh('release', 'create', TAG, '--repo', DEPOT,
               '--title', 'MIRRORYN — Cellule 01 · version 1.0',
               '--draft', '--verify-tag', '--notes-file', str(notes))
            release = lire_release()
            if release is None:
                raise RuntimeError('Le brouillon de Release n’a pas été retrouvé après sa création.')

        actifs = {actif['name']: actif for actif in release['assets']}
        for chemin in chemins:
            actif = actifs.get(chemin.name)
            if actif:
                verifier_piece_jointe(actif, chemin)
                continue
            print(f"Envoi de {chemin.name} ({ATTENDU[chemin.name]['size'] / 1_000_000:.1f} Mo)…")
            gh('release', 'upload', TAG, str(chemin), '--repo', DEPOT)

        release = lire_release()
        if release is None:
            raise RuntimeError('La Release est absente après l’envoi.')
        actifs = {actif['name']: actif for actif in release['assets']}
        for chemin in chemins:
            actif = actifs.get(chemin.name)
            if not actif:
                raise RuntimeError(f'Pièce jointe absente après l’envoi : {chemin.name}.')
            verifier_piece_jointe(actif, chemin)

        # Publier les notes finales seulement après la vérification de toutes les pièces.
        if release.get('body', '') != corps_attendu:
            print('Mise à jour des notes de la Release après vérification des archives…')
            gh('release', 'edit', TAG, '--repo', DEPOT, '--notes-file', str(notes))
            release = lire_release()
            if release is None or release.get('body', '') != corps_attendu:
                raise RuntimeError('Les notes finales de la Release n’ont pas pu être vérifiées.')

        # Une création interrompue reste un brouillon, invisible au public.
        if release.get('isDraft'):
            print('Publication du brouillon après vérification des assets et des notes…')
            gh('release', 'edit', TAG, '--repo', DEPOT, '--draft=false')
            release = lire_release()
            if release is None or release.get('isDraft'):
                raise RuntimeError('La Release reste en brouillon après la publication.')

        print(f"\nRelease vérifiée : {release['url']}")
        for chemin in chemins:
            actif = actifs[chemin.name]
            print(f"  {actif['name']} — {actif['size']:,} octets — {actif.get('browser_download_url', 'pièce jointe vérifiée')}")
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    main()

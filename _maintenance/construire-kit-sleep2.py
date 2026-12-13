"""Reconstruit assets/jeux/SLEEP_MY_LITTLE_ONE_2-kit.zip depuis _exe-sleep2/ (sans dépendance).

Usage : python3 _maintenance/construire-kit-sleep2.py [--check]

Le kit publié doit rester identique aux sources de _exe-sleep2/. Les dates des entrées
sont figées pour que deux constructions produisent le même fichier.
"""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '_exe-sleep2'
ARCHIVE = ROOT / 'assets/jeux/SLEEP_MY_LITTLE_ONE_2-kit.zip'
DATE = (2026, 11, 29, 0, 0, 0)
FICHIERS = (
    ('fabriquer_exe.py', 'fabriquer_exe.py'),
    ('construire_exe.bat', 'construire_exe.bat'),
    ('LIRE-MOI.txt', 'LIRE-MOI.txt'),
    ('LICENCE-JEU.txt', 'LICENCE-SLEEP-MY-LITTLE-ONE-2.txt'),
)


def construire():
    with ZipFile(ARCHIVE, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for source, destination in FICHIERS:
            info = ZipInfo('SLEEP_MY_LITTLE_ONE_2-kit/' + destination, date_time=DATE)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (SOURCE / source).read_bytes())
    return hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()


def verifier():
    with ZipFile(ARCHIVE) as archive:
        noms = archive.namelist()
        attendus = ['SLEEP_MY_LITTLE_ONE_2-kit/' + destination for _, destination in FICHIERS]
        if sorted(noms) != sorted(attendus):
            return 'entrées différentes : ' + ', '.join(sorted(set(noms) ^ set(attendus)))
        for source, destination in FICHIERS:
            contenu = archive.read('SLEEP_MY_LITTLE_ONE_2-kit/' + destination)
            if contenu != (SOURCE / source).read_bytes():
                return 'contenu différent de _exe-sleep2/' + source
    return None


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    options = parser.parse_args()
    if options.check:
        ecart = verifier()
        if ecart:
            raise SystemExit('Kit du jeu à reconstruire : ' + ecart)
        print('Kit du jeu à jour.')
    else:
        print('Kit du jeu reconstruit : sha256 =', construire())

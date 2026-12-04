"""Construit assets/code/dans-le-viseur-kit.zip depuis _kit-viseur/ (sans dépendance).

Usage : python3 _maintenance/construire-kit-viseur.py [--check]

Le kit publié doit rester identique aux sources de _kit-viseur/. Les dates des
entrées sont figées pour que deux constructions produisent le même fichier.
"""

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "_kit-viseur"
ARCHIVE = ROOT / "assets/code/dans-le-viseur-kit.zip"
DATE = (2026, 12, 2, 0, 0, 0)
RACINE = "dans-le-viseur-kit/"
EXCLUS = {"__pycache__", "sauvegarde.json"}
FICHIERS = sorted(
    chemin.relative_to(SOURCE).as_posix()
    for chemin in SOURCE.rglob("*")
    if chemin.is_file()
    and not any(part in EXCLUS for part in chemin.parts)
    and chemin.suffix != ".pyc"
)


def construire():
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for nom in FICHIERS:
            info = ZipInfo(RACINE + nom, date_time=DATE)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (SOURCE / nom).read_bytes())
    return hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()


def verifier():
    """Le ZIP publié doit contenir exactement les fichiers de _kit-viseur/, à l'octet près."""
    with ZipFile(ARCHIVE) as archive:
        noms = archive.namelist()
        attendus = [RACINE + nom for nom in FICHIERS]
        if sorted(noms) != sorted(attendus):
            return 'entrées différentes : ' + ', '.join(sorted(set(noms) ^ set(attendus)))
        for nom in FICHIERS:
            if archive.read(RACINE + nom) != (SOURCE / nom).read_bytes():
                return 'contenu différent de _kit-viseur/' + nom
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    if options.check:
        ecart = verifier()
        if ecart:
            raise SystemExit("Kit du guide différent : " + ecart)
        print("Kit du guide identique aux sources.")
    else:
        print("Kit du guide reconstruit : sha256 =", construire())

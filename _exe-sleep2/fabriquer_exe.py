"""Fabrique SLEEP_MY_LITTLE_ONE_2.exe a partir de SLEEP_MY_LITTLE_ONE_2.py, puis le teste.

Le jeu est un HTML/JavaScript embarque dans un lanceur Python (bibliotheque standard
uniquement). Le .exe ouvre le jeu dans le navigateur par defaut via un petit serveur
local. Aucune bibliotheque de jeu (pygame) n'est necessaire.

Le plus simple sous Windows : double-cliquer sur construire_exe.bat (meme dossier).
Sinon :  python fabriquer_exe.py [--source chemin/SLEEP_MY_LITTLE_ONE_2.py] [--sortie dossier]

Ce que fait ce script, dans l'ordre :
  1. il lit le nom et la version du jeu dans le fichier .py (GAME_NAME et VERSION) ;
  2. il verifie le code sans ecran : le lanceur extrait le jeu, demarre le serveur local,
     sert game.html et ecrit un rapport JSON (variable d'environnement SLEEP2_AUTOTEST) ;
  3. il fabrique le .exe avec PyInstaller : un seul fichier, sans console, icone si presente ;
  4. il teste le .exe obtenu de la meme facon (sans ecran) ;
  5. il compare les bibliotheques contenues dans le .exe a celles decrites dans
     assets/jeux/LICENCES-TIERS-SLEEP-2.txt ;
  6. il range le .exe et sa fiche (taille, empreinte SHA-256) dans le dossier de sortie.

Rien n'est installe par ce script. Il faut avoir fait une fois :
    python -m pip install pyinstaller
(construire_exe.bat le fait tout seul.)
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap

ICI = os.path.dirname(os.path.abspath(__file__))
NOM_SOURCE = "SLEEP_MY_LITTLE_ONE_2.py"
NOM_FICHE = "SLEEP_MY_LITTLE_ONE_2-fiche.txt"
NOM_JEU_DEFAUT = "SLEEP, MY LITTLE ONE 2"
SOUS_WINDOWS = sys.platform.startswith("win")
NOM_PROGRAMME = "SLEEP_MY_LITTLE_ONE_2.exe" if SOUS_WINDOWS else "SLEEP_MY_LITTLE_ONE_2"
ICONE = os.path.join(ICI, "sleep-my-little-one-2.ico")


# Bibliotheques contenues dans le .exe publie et decrites dans LICENCES-TIERS-SLEEP-2.txt.
# Lanceur Python standard + bootloader PyInstaller + runtime Microsoft. Pas de pygame/SDL.
COMPOSANTS_DECRITS = frozenset({
    "python313.dll", "_bz2.pyd", "_ctypes.pyd", "_decimal.pyd", "_hashlib.pyd", "_lzma.pyd",
    "_queue.pyd", "_socket.pyd", "_ssl.pyd", "_wmi.pyd", "select.pyd", "unicodedata.pyd",
    "libcrypto-3.dll", "libffi-8.dll", "libssl-3.dll",
    "vcruntime140.dll", "vcruntime140_1.dll", "ucrtbase.dll",
})


class Echec(Exception):
    """Erreur expliquee en clair a l'utilisateur."""


def dire(message: str = "") -> None:
    try:
        print(message, flush=True)
    except UnicodeEncodeError:
        print(message.encode("ascii", "replace").decode("ascii"), flush=True)


def annoter(niveau: str, message: str) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        propre = message.replace("%", "%25").replace("\r", "").replace("\n", "%0A")
        print(f"::{niveau} title=SLEEP MY LITTLE ONE 2::{propre}", flush=True)


def trouver_source(demande: str | None) -> str:
    candidats = [demande] if demande else [
        os.path.join(ICI, NOM_SOURCE),
        os.path.join(os.getcwd(), NOM_SOURCE),
        os.path.join(ICI, "..", "assets", "jeux", NOM_SOURCE),
    ]
    for chemin in candidats:
        if chemin and os.path.isfile(chemin):
            return os.path.abspath(chemin)
    raise Echec("Fichier du jeu introuvable. Mets SLEEP_MY_LITTLE_ONE_2.py dans le meme dossier que ce script,\n"
                "ou indique son emplacement :  python fabriquer_exe.py --source chemin/SLEEP_MY_LITTLE_ONE_2.py")


def lire_constante(texte: str, nom: str, defaut: str | None = None) -> str:
    trouve = re.search(rf'^{nom}\s*=\s*"([^"]+)"', texte, re.MULTILINE)
    if trouve:
        return trouve.group(1)
    if defaut is not None:
        return defaut
    raise Echec(f'La ligne  {nom} = "..."  est introuvable dans le fichier du jeu.')


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def empreinte_source(chemin: str) -> str:
    with open(chemin, "rb") as f:
        return empreinte(f.read().replace(b"\r\n", b"\n"))


def version_modules() -> dict[str, str]:
    versions = {"Python": platform.python_version()}
    try:
        from importlib.metadata import PackageNotFoundError, version
    except ImportError:
        return versions
    try:
        versions["pyinstaller"] = version("pyinstaller")
    except PackageNotFoundError:
        pass
    return versions


def verifier_outils() -> dict[str, str]:
    versions = version_modules()
    if "pyinstaller" not in versions:
        raise Echec("Il manque : pyinstaller.\nInstalle-le avec :\n    "
                    + os.path.basename(sys.executable) + " -m pip install pyinstaller")
    return versions


def fichier_version(dossier: str, nom_jeu: str, version: str) -> str:
    nombres = [int(n) for n in re.findall(r"\d+", version)][:4]
    nombres += [0] * (4 - len(nombres))
    quad = tuple(nombres)
    annee = datetime.date.today().year
    contenu = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers={quad}, prodvers={quad}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040C04B0', [
      StringStruct('CompanyName', 'Quanthevaris'),
      StringStruct('FileDescription', '{nom_jeu}'),
      StringStruct('FileVersion', '{".".join(str(n) for n in quad)}'),
      StringStruct('InternalName', 'SLEEP_MY_LITTLE_ONE_2'),
      StringStruct('LegalCopyright', '(c) {annee} Quanthevaris. Tous droits reserves.'),
      StringStruct('OriginalFilename', 'SLEEP_MY_LITTLE_ONE_2.exe'),
      StringStruct('ProductName', '{nom_jeu}'),
      StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [0x040C, 1200])])
  ]
)
"""
    chemin = os.path.join(dossier, "version_exe.txt")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(contenu)
    return chemin


def tester(commande: list[str], dossier: str, nom: str, programme_final: bool) -> dict:
    """Lance le programme en mode autotest (sans ecran) et verifie son rapport JSON."""
    profil = os.path.join(dossier, f"profil_{nom}")
    os.makedirs(profil, exist_ok=True)
    rapport = os.path.join(dossier, f"rapport_{nom}.json")
    env = dict(os.environ)
    env.update({
        "SLEEP2_AUTOTEST": rapport,
        "APPDATA": os.path.join(profil, "AppData", "Roaming"),
        "LOCALAPPDATA": os.path.join(profil, "AppData", "Local"),
        "USERPROFILE": profil, "HOME": profil,
        "XDG_DATA_HOME": os.path.join(profil, "donnees"),
    })
    try:
        resultat = subprocess.run(commande, env=env, timeout=180, capture_output=True, text=True, errors="replace")
    except subprocess.TimeoutExpired:
        raise Echec(f"Test '{nom}' : le programme ne s'est pas ferme tout seul apres 3 minutes.")
    try:
        with open(rapport, encoding="utf-8") as f:
            donnees = json.load(f)
    except (OSError, ValueError):
        raise Echec(f"Test '{nom}' : rapport absent (code de sortie {resultat.returncode}).\n"
                    + (resultat.stderr or resultat.stdout or "")[-1500:])
    if resultat.returncode != 0 or not donnees.get("ok"):
        raise Echec(f"Test '{nom}' : le programme signale un probleme (code {resultat.returncode}).\n"
                    + str(donnees.get("error") or donnees)[-1500:])
    if bool(donnees.get("frozen")) != programme_final:
        raise Echec(f"Test '{nom}' : type de programme inattendu (frozen={donnees.get('frozen')}).")
    for cle in ("statut_200", "canvas_present", "avertissement_present", "aucune_url_externe"):
        if not donnees.get(cle):
            raise Echec(f"Test '{nom}' : controle '{cle}' en echec.")
    return donnees


def fabriquer(source: str, travail: str, nom_jeu: str, version: str) -> str:
    commande = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
        "--onefile",
        "--windowed",                   # pas de console ; une petite fenêtre Windows garde le serveur ouvert
        "--noupx",                      # pas de compression UPX (fausses alertes antivirus)
        "--name", "SLEEP_MY_LITTLE_ONE_2",
        "--distpath", os.path.join(travail, "sortie"),
        "--workpath", os.path.join(travail, "construction"),
        "--specpath", travail,
        "--exclude-module", "numpy", "--exclude-module", "tkinter", "--exclude-module", "unittest",
        "--exclude-module", "pydoc", "--exclude-module", "doctest",
    ]
    if SOUS_WINDOWS:
        if os.path.isfile(ICONE):
            commande += ["--icon", ICONE]
        commande += ["--version-file", fichier_version(travail, nom_jeu, version)]
    commande.append(source)
    resultat = subprocess.run(commande, capture_output=True, text=True, errors="replace")
    programme = os.path.join(travail, "sortie", NOM_PROGRAMME)
    if resultat.returncode != 0 or not os.path.isfile(programme):
        raise Echec("PyInstaller n'a pas reussi a fabriquer le programme :\n" + (resultat.stderr or resultat.stdout)[-3000:])
    return programme


def composants_du_programme(programme: str) -> list[str]:
    try:
        from PyInstaller.archive.readers import CArchiveReader
        noms = list(CArchiveReader(programme).toc)
    except Exception:
        return []
    fichiers = {nom.replace("\\", "/").rsplit("/", 1)[-1].lower() for nom in noms}
    return sorted(f for f in fichiers
                  if f.endswith((".dll", ".pyd", ".ttf", ".so", ".dylib")) and not f.startswith("api-ms-win-")
                  and ".cp3" not in f)


def ecrire_fiche(chemin: str, nom_jeu: str, version: str, programme: str, source: str,
                 versions: dict[str, str], rapport: dict, composants: list[str]) -> str:
    with open(programme, "rb") as f:
        donnees = f.read()
    taille = len(donnees)
    lieu = "GitHub Actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "un ordinateur personnel"
    commit = os.environ.get("GITHUB_SHA", "")
    lignes = [
        f"{nom_jeu} {version} — fichier {NOM_PROGRAMME}",
        "",
        f"Taille : {taille} octets ({taille / 1_000_000:.1f} Mo)".replace(".", ",", 1),
        f"SHA-256 du programme : {empreinte(donnees)}",
        f"SHA-256 du code source : {empreinte_source(source)}",
        "",
        f"Fabriqué le {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d à %H:%M} UTC sur {lieu}"
        f" ({platform.system()} {platform.release()}, {platform.machine()})",
        f"à partir de {NOM_SOURCE}" + (f" (commit {commit[:10]})" if commit else "") + ".",
        f"Outils : Python {versions['Python']}, PyInstaller {versions.get('pyinstaller', '?')}.",
        "",
        "Vérifications automatiques faites sur ce fichier avant sa publication :",
        "  - lance dans un profil vide, sans écran : le jeu est extrait et servi par le serveur local ;",
        "  - game.html répondu avec le statut 200, canvas de jeu présent ;",
        "  - avertissement de contenu et notice de santé présents au premier lancement ;",
        "  - aucune URL externe dans le jeu (fonctionnement hors ligne) ;",
        f"  - port local stable : {rapport.get('port_stable')} (port {rapport.get('port')}).",
        "",
        "Vérifier le fichier téléchargé sous Windows (PowerShell) :",
        f"    Get-FileHash {NOM_PROGRAMME} -Algorithm SHA256",
        "Le résultat doit être identique à la ligne « SHA-256 du programme » ci-dessus.",
        "",
        "Bibliothèques contenues dans le programme (auteurs et licences : LICENCES-TIERS-SLEEP-2.txt) :",
        *textwrap.wrap(", ".join(composants) or "liste non disponible", width=96, initial_indent="    ",
                       subsequent_indent="    ", break_on_hyphens=False),
        "",
    ]
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lignes))
    return empreinte(donnees)


def principal() -> int:
    analyse = argparse.ArgumentParser(description="Fabrique et teste SLEEP_MY_LITTLE_ONE_2.exe")
    analyse.add_argument("--source", help="chemin de SLEEP_MY_LITTLE_ONE_2.py")
    analyse.add_argument("--sortie", help="dossier ou ranger le .exe")
    options = analyse.parse_args()

    source = trouver_source(options.source)
    sortie = os.path.abspath(options.sortie or os.path.dirname(source))
    with open(source, encoding="utf-8") as f:
        texte = f.read()
    nom_jeu = lire_constante(texte, "GAME_NAME", NOM_JEU_DEFAUT)
    version = lire_constante(texte, "VERSION", "1.0")
    versions = verifier_outils()
    dire(f"== {nom_jeu} {version} ==")
    dire(f"Code du jeu : {source}")
    dire("Outils      : " + ", ".join(f"{nom} {numero}" for nom, numero in versions.items()))
    if not SOUS_WINDOWS:
        dire("Remarque    : un .exe Windows ne se fabrique que sous Windows. Ici, le programme obtenu\n"
             "              sera celui de ce systeme (" + platform.system() + ").")

    travail = tempfile.mkdtemp(prefix="sleep_my_little_one_2_exe_")
    try:
        dire("\n[1/4] Verification du code (sans ecran)...")
        rapport_code = tester([sys.executable, source], travail, "code", programme_final=False)
        dire("      OK")

        dire("[2/4] Fabrication du programme avec PyInstaller (1 a 3 minutes)...")
        programme = fabriquer(source, travail, nom_jeu, version)
        dire(f"      OK ({os.path.getsize(programme) / 1_000_000:.1f} Mo)")

        dire("[3/4] Test du programme fabrique (sans ecran)...")
        rapport = tester([programme], travail, "programme", programme_final=True)
        dire("      OK")

        dire("[4/4] Rangement...")
        composants = composants_du_programme(programme)
        nouveaux = sorted(set(composants) - COMPOSANTS_DECRITS) if SOUS_WINDOWS else []
        os.makedirs(sortie, exist_ok=True)
        destination = os.path.join(sortie, NOM_PROGRAMME)
        shutil.copyfile(programme, destination)
        shutil.copymode(programme, destination)
        somme = ecrire_fiche(os.path.join(sortie, NOM_FICHE), nom_jeu, version, destination, source, versions,
                             rapport, composants)
        if os.environ.get("SLEEP2_GARDER_RAPPORTS"):
            for nom in ("rapport_programme.json",):
                if os.path.isfile(os.path.join(travail, nom)):
                    shutil.copyfile(os.path.join(travail, nom), os.path.join(sortie, nom))
    finally:
        shutil.rmtree(travail, ignore_errors=True)

    taille = os.path.getsize(destination)
    dire(f"\nTermine : {destination}")
    dire(f"Taille  : {taille / 1_000_000:.1f} Mo   -   SHA-256 : {somme}")
    dire(f"Fiche   : {os.path.join(sortie, NOM_FICHE)}")
    if nouveaux:
        message = ("Ce .exe contient des bibliotheques non decrites dans assets/jeux/LICENCES-TIERS-SLEEP-2.txt : "
                   + ", ".join(nouveaux) + ". Complete ce fichier avant de publier. Pour un usage personnel, rien a faire.")
        dire("\nATTENTION : " + message)
        annoter("warning", message)
    annoter("notice", f"{nom_jeu} {version} : {NOM_PROGRAMME} fabrique et teste. Taille {taille} octets. SHA-256 {somme}. "
                      f"Python {versions['Python']}, PyInstaller {versions.get('pyinstaller', '?')}. "
                      f"{len(composants)} bibliotheques" + (f" dont {len(nouveaux)} NON DECRITES." if nouveaux else ", toutes decrites."))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Echec as erreur:
        dire("\nECHEC : " + str(erreur))
        annoter("error", str(erreur))
        sys.exit(1)

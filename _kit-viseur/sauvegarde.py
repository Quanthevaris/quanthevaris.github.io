"""Sauvegarde des records et des paramètres, dans un fichier JSON."""

import copy
import json
import sys
from pathlib import Path

from config import DIFFICULTE, SENSIBILITE


def dossier_donnees():
    """Dossier où écrire la sauvegarde : à côté du programme, même dans un .exe."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


CHEMIN = dossier_donnees() / "sauvegarde.json"
DEFAUTS = {
    "parametres": {"volume_musique": 0.5, "volume_effets": 0.8, "sensibilite": SENSIBILITE,
                   "difficulte": DIFFICULTE, "plein_ecran": False},
    "records": {},
}


def charger(chemin=CHEMIN):
    """Lit la sauvegarde ; renvoie les valeurs par défaut si elle est absente ou abîmée."""
    donnees = copy.deepcopy(DEFAUTS)
    try:
        contenu = json.loads(Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return donnees
    for cle, valeur in contenu.items():
        if cle in donnees and isinstance(valeur, dict):
            donnees[cle].update(valeur)
    return donnees


def enregistrer(donnees, chemin=CHEMIN):
    """Écrit la sauvegarde sur le disque."""
    Path(chemin).write_text(json.dumps(donnees, indent=2), encoding="utf-8")


def ajouter_record(donnees, numero, score):
    """Garde le meilleur score d'une mission ; renvoie True si c'est un nouveau record."""
    if score > donnees["records"].get(str(numero), 0):
        donnees["records"][str(numero)] = score
        return True
    return False

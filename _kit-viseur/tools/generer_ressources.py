"""Génère les images et les sons du jeu, sans récupérer un seul fichier tiers.

    python tools/generer_ressources.py

Les images sont dessinées au pixel ; les sons sont calculés comme des formes
d'onde (sinus amorti, bruit filtré). Relancer le script reproduit exactement
les mêmes fichiers : le hasard des étoiles de cible est fixé par une graine.
"""

import math
import random
import wave
from pathlib import Path

import pygame

RACINE = Path(__file__).resolve().parent.parent
IMAGES = RACINE / "assets" / "images"
SONS = RACINE / "assets" / "sons"
FREQUENCE = 44100


# ---------------------------------------------------------------- images

def dessiner_cible(taille=256):
    """Cible fixe : disques rouges concentriques sur fond transparent."""
    surface = pygame.Surface((taille, taille), pygame.SRCALPHA)
    centre, rayon = taille // 2, taille // 2 - 4
    for part, couleur in ((1.0, (226, 232, 240)), (0.82, (220, 60, 60)),
                          (0.58, (241, 247, 253)), (0.34, (220, 60, 60)),
                          (0.14, (255, 138, 43))):
        pygame.draw.circle(surface, couleur, (centre, centre), round(rayon * part))
    pygame.draw.circle(surface, (120, 20, 20), (centre, centre), rayon, 3)
    return surface


def dessiner_drone(largeur=384, hauteur=192):
    """Cible mobile : un drone de profil, deux fois plus large que haut."""
    surface = pygame.Surface((largeur, hauteur), pygame.SRCALPHA)
    hasard = random.Random(11)
    cx, cy = largeur // 2, hauteur // 2
    # Deux rotors, avec un halo qui tourne.
    for cote in (-1, 1):
        rx = cx + cote * 118
        pygame.draw.circle(surface, (0, 210, 255, 70), (rx, cy - 42), 46)
        pygame.draw.circle(surface, (161, 177, 198), (rx, cy - 42), 7)
        for _ in range(26):
            angle = hasard.uniform(0, math.tau)
            long = hasard.uniform(18, 44)
            pygame.draw.line(surface, (0, 210, 255),
                             (rx, cy - 42),
                             (rx + long * math.cos(angle), cy - 42 + long * math.sin(angle)), 2)
        pygame.draw.line(surface, (120, 135, 155), (rx, cy - 36), (cx + cote * 34, cy + 6), 6)
    # Fuselage et nez.
    pygame.draw.ellipse(surface, (226, 232, 240), (cx - 74, cy - 26, 148, 66))
    pygame.draw.ellipse(surface, (220, 60, 60), (cx - 46, cy - 12, 92, 38))
    pygame.draw.circle(surface, (255, 138, 43), (cx, cy + 7), 13)
    pygame.draw.polygon(surface, (120, 135, 155), [(cx + 74, cy - 4), (cx + 104, cy + 7),
                                                   (cx + 74, cy + 20)])
    return surface


# ---------------------------------------------------------------- sons

def ecrire_wave(chemin, echantillons):
    """Écrit une liste de valeurs entre -1 et 1 dans un fichier WAV 16 bits mono."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(chemin), "w") as fichier:
        fichier.setnchannels(1)
        fichier.setsampwidth(2)
        fichier.setframerate(FREQUENCE)
        fichier.writeframes(b"".join(
            int(max(-1, min(1, valeur)) * 32767).to_bytes(2, "little", signed=True)
            for valeur in echantillons))


def sinus(frequence, duree, volume=0.6, amorti=6.0, phase=0.0):
    """Sinus amorti : le son de base des effets."""
    return [volume * math.exp(-amorti * t / duree) * math.sin(math.tau * frequence * t + phase)
            for t in (i / FREQUENCE for i in range(int(duree * FREQUENCE)))]


def bruit(duree, volume=0.5, amorti=12.0, graine=3, passe=0.35):
    """Bruit filtré : imite le souffle d'un impact ou d'une recharge."""
    hasard = random.Random(graine)
    sortie, precedent = [], 0.0
    for i in range(int(duree * FREQUENCE)):
        valeur = hasard.uniform(-1, 1)
        precedent += passe * (valeur - precedent)
        sortie.append(volume * math.exp(-amorti * (i / FREQUENCE) / duree) * precedent)
    return sortie


def melanger(*pistes):
    """Additionne plusieurs pistes de même longueur (la plus courte décide)."""
    return [sum(piste[i] for piste in pistes if i < len(piste))
            for i in range(min(len(piste) for piste in pistes))]


def generer_sons():
    """Les six effets et la musique d'ambiance."""
    # Tir : départ sec, puis souffle grave qui s'éteint.
    ecrire_wave(SONS / "tir.wav", melanger(bruit(0.22, 0.55, 16, 5, 0.5),
                                           sinus(110, 0.22, 0.5, 14)))
    # Impact : bois creux, deux sinus proches qui battent.
    ecrire_wave(SONS / "impact.wav", melanger(sinus(320, 0.18, 0.45, 18),
                                              sinus(410, 0.18, 0.3, 20)))
    # Centre : deux notes montantes, franches.
    ecrire_wave(SONS / "centre.wav", melanger(sinus(880, 0.26, 0.35, 8),
                                              [0.0] * int(0.07 * FREQUENCE) + sinus(1320, 0.19, 0.3, 9)))
    # Recharge : deux cliquetis métalliques.
    ecrire_wave(SONS / "recharge.wav", melanger(bruit(0.1, 0.4, 26, 9, 0.7),
                                                [0.0] * int(0.16 * FREQUENCE) + bruit(0.12, 0.45, 22, 13, 0.75)))
    # Clic : menu, très court.
    ecrire_wave(SONS / "clic.wav", sinus(660, 0.05, 0.25, 30))
    # Médaille : arpège de trois notes.
    note = int(0.11 * FREQUENCE)
    ecrire_wave(SONS / "medaille.wav", melanger(sinus(523, 0.36, 0.22, 6),
                                                [0.0] * note + sinus(659, 0.25, 0.22, 7),
                                                [0.0] * (2 * note) + sinus(784, 0.14, 0.24, 8)))
    # Musique : nappe lente de deux voix, bouclée proprement sur 8 secondes.
    duree = 8.0
    total = int(duree * FREQUENCE)
    nappe = []
    for i in range(total):
        t = i / FREQUENCE
        fondu = min(1.0, t / 1.2, (duree - t) / 1.2)   # pas de clic au bouclage
        nappe.append(fondu * (0.13 * math.sin(math.tau * 55 * t)
                              + 0.09 * math.sin(math.tau * 82.5 * t + 1.1)
                              + 0.05 * math.sin(math.tau * 110 * t + 2.3)))
    ecrire_wave(SONS / "musique.wav", nappe)


# ---------------------------------------------------------------- principal

def main():
    pygame.init()
    pygame.display.set_mode((320, 240))          # surface de travail, invisible
    IMAGES.mkdir(parents=True, exist_ok=True)
    pygame.image.save(dessiner_cible(), str(IMAGES / "cible.png"))
    pygame.image.save(dessiner_drone(), str(IMAGES / "drone.png"))
    generer_sons()
    for dossier, motif in ((IMAGES, "*.png"), (SONS, "*.wav")):
        for fichier in sorted(dossier.glob(motif)):
            print(f"{fichier.relative_to(RACINE)}  {fichier.stat().st_size} octets")


if __name__ == "__main__":
    main()

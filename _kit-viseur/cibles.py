"""Cibles du jeu : fixes sur leur poteau ou mobiles dans les airs."""

import math
import random
from pathlib import Path

import pygame

from config import DUREE_CHUTE, GRIS, LARGEUR, TAILLE_CIBLE, sol

DOSSIER = Path(__file__).parent / "assets" / "images"
IMAGES = {}


def charger_image(nom):
    """Charge une image une seule fois, en gardant son fond transparent."""
    if nom not in IMAGES:
        IMAGES[nom] = pygame.image.load(DOSSIER / f"{nom}.png").convert_alpha()
    return IMAGES[nom]


class Cible:
    """Une cible : sa place, sa taille, son mouvement et ses zones."""

    def __init__(self, genre, distance, x, vitesse=0.0):
        self.genre = genre              # "fixe" ou "mobile"
        self.distance = distance        # en mètres
        self.rayon = TAILLE_CIBLE / distance
        self.x = x
        self.y = sol(distance) - self.rayon * (3 if genre == "fixe" else 6)
        self.vitesse = vitesse          # en pixels par seconde
        self.direction = 1
        self.image = charger_image("cible" if genre == "fixe" else "drone")
        self.touchee = False
        self.chute = 0.0
        self.taille = 0
        self.image_zoom = None

    def mettre_a_jour(self, dt):
        """Fait bouger la cible."""
        if self.touchee:
            self.chute += dt
            self.x += self.vitesse * self.direction * dt
            if not 90 < self.x < LARGEUR - 90:
                self.direction = -self.direction
                self.x = min(max(self.x, 90), LARGEUR - 90)

    def toucher(self, x, y):
        """Zone touchée par un point d'impact : 'centre', 'bord' ou None."""
        ecart = math.hypot(x - self.x, y - self.y)
        if ecart <= self.rayon / 3:
            return "centre"
        if ecart <= self.rayon:
            return "bord"
        return None

    def dessiner(self, ecran, lunette):
        """Affiche la cible agrandie par le zoom, avec son poteau si elle est fixe."""
        if self.chute > DUREE_CHUTE:
            return
        x, y = lunette.vers_ecran((self.x, self.y))
        taille = max(2, round(self.rayon * 2 * lunette.zoom))  # diamètre du disque à l'écran
        largeur = round(taille * self.image.get_width() / self.image.get_height())
        if taille != self.taille:  # l'image agrandie n'est recalculée que si le zoom change
            self.taille = taille
            self.image_zoom = pygame.transform.smoothscale(self.image, (largeur, taille))
        image = self.image_zoom
        if self.touchee:
            image = image.copy()
            image.set_alpha(int(255 * (1 - self.chute / DUREE_CHUTE)))
            y += self.chute * 220
        if self.genre == "fixe" and not self.touchee:
            _, sol_y = lunette.vers_ecran((self.x, sol(self.distance)))
            pygame.draw.line(ecran, GRIS, (x, y + taille / 2), (x, sol_y),
                             max(1, round(self.rayon * 0.25 * lunette.zoom)))
        ecran.blit(image, (x - largeur / 2, y - taille / 2))


def creer_cible(genre, distance, vitesse=0.0):
    """Crée une cible placée au hasard sur toute la largeur du terrain."""
    return Cible(genre, distance, random.uniform(90, LARGEUR - 90), vitesse)

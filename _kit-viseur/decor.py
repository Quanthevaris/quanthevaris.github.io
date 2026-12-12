"""Décor du terrain : ciel, étoiles, ville à l'horizon et sol en bandes."""

import random

import pygame

from config import (CIEL_BAS, CIEL_HAUT, ETOILE, FENETRE, HAUTEUR, HORIZON, LARGEUR,
                    LIGNE_SOL, LUNE, SOL_LOIN, SOL_PROCHE, VILLE, sol)


def melanger(couleur_a, couleur_b, t):
    """Couleur intermédiaire entre deux couleurs ; t va de 0 à 1."""
    return tuple(int(a + (b - a) * t) for a, b in zip(couleur_a, couleur_b))


def creer_decor(echelle=2):
    """Dessine le décor une seule fois et renvoie l'image.

    Elle est deux fois plus grande que l'écran : le zoom de la lunette
    agrandit une zone déjà détaillée, donc l'image reste nette.
    """
    image = pygame.Surface((LARGEUR * echelle, HAUTEUR * echelle))
    e = echelle

    # Ciel : un dégradé vertical, une ligne par rangée de pixels.
    for y in range(HORIZON):
        couleur = melanger(CIEL_HAUT, CIEL_BAS, y / HORIZON)
        pygame.draw.line(image, couleur, (0, y * e), (LARGEUR * e, y * e), e)

    # Étoiles, lune et ville : un hasard reproductible grâce à la graine.
    hasard = random.Random(7)
    for _ in range(160):
        x, y = hasard.randrange(LARGEUR), hasard.randrange(HORIZON - 40)
        pygame.draw.circle(image, ETOILE, (x * e, y * e), hasard.choice((1, 1, 2)) * e)
    pygame.draw.circle(image, melanger(CIEL_HAUT, LUNE, 0.12), (1040 * e, 96 * e), 52 * e)
    pygame.draw.circle(image, LUNE, (1040 * e, 96 * e), 30 * e)

    x = 0
    while x < LARGEUR:
        largeur, hauteur = hasard.randrange(44, 92), hasard.randrange(24, 104)
        pygame.draw.rect(image, VILLE, (x * e, (HORIZON - hauteur) * e, largeur * e, hauteur * e))
        for _ in range(hauteur // 16):  # quelques fenêtres allumées
            fx = x + hasard.randrange(6, largeur - 8)
            fy = HORIZON - hauteur + hasard.randrange(6, hauteur - 8)
            pygame.draw.rect(image, FENETRE, (fx * e, fy * e, 4 * e, 6 * e))
        x += largeur + hasard.randrange(4, 18)

    # Sol : une bande par tranche de 50 m, de plus en plus claire au loin.
    for distance in range(0, 401, 50):
        y = sol(distance)
        couleur = melanger(SOL_PROCHE, SOL_LOIN, distance / 400)
        pygame.draw.rect(image, couleur, (0, y * e, LARGEUR * e, (HAUTEUR - y) * e))
        pygame.draw.line(image, LIGNE_SOL, (0, y * e), (LARGEUR * e, y * e), e)

    return image

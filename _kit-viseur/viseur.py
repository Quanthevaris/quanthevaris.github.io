"""Viseur : réticule qui suit la souris, balancement, apnée et lunette."""

import math

import pygame

from config import (CYAN, HAUTEUR, LARGEUR, NOIR, ORANGE, RAYON_LUNETTE, SOUFFLE_MAX,
                    VITESSE_ZOOM, ZOOM_MAX)


class Viseur:
    """Point visé par le joueur, avec son balancement naturel."""

    def __init__(self):
        self.x = LARGEUR / 2
        self.y = HAUTEUR / 2
        self.temps = 0.0
        self.souffle = SOUFFLE_MAX
        self.stable = False
        self.essouffle = False

    def deplacer(self, rel, sensibilite, zoom):
        """Déplace la visée selon la souris, réglée par la sensibilité et le zoom."""
        self.x = min(max(self.x + rel[0] * sensibilite / zoom, 0), LARGEUR)
        self.y = min(max(self.y + rel[1] * sensibilite / zoom, 0), HAUTEUR)

    def mettre_a_jour(self, dt, apnee):
        """Fait avancer le temps et gère le souffle (touche Maj)."""
        self.temps += dt
        self.stable = apnee and not self.essouffle
        if self.stable:
            self.souffle -= dt
            if self.souffle <= 0:
                self.essouffle = True
        else:
            self.souffle = min(SOUFFLE_MAX, self.souffle + dt * 0.8)
            if self.souffle > SOUFFLE_MAX / 2:
                self.essouffle = False

    def position(self, amplitude):
        """Point réellement visé : la visée plus le balancement."""
        if self.stable:
            amplitude *= 0.25
        elif self.essouffle:
            amplitude *= 1.6
        dx = amplitude * math.sin(self.temps * 2.3)
        dy = amplitude * 0.7 * math.sin(self.temps * 3.7 + 1.0)
        return self.x + dx, self.y + dy

    def dessiner(self, ecran, point):
        """Réticule simple, affiché quand la lunette n'est pas utilisée."""
        x, y = int(point[0]), int(point[1])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pygame.draw.line(ecran, CYAN, (x + dx * 6, y + dy * 6), (x + dx * 18, y + dy * 18), 2)
        pygame.draw.circle(ecran, CYAN, (x, y), 2)


class Lunette:
    """Lunette de sniper : zoom progressif et masque circulaire."""

    def __init__(self):
        self.active = False
        self.zoom = 1.0
        self.vue = (0.0, 0.0, float(LARGEUR), float(HAUTEUR))
        self.masque = self.creer_masque()

    def basculer(self):
        """Allume ou éteint la lunette."""
        self.active = not self.active

    def mettre_a_jour(self, dt, point):
        """Rapproche le zoom de sa cible et recadre la vue sur le point visé."""
        cible = ZOOM_MAX if self.active else 1.0
        pas = VITESSE_ZOOM * dt
        if self.zoom < cible:
            self.zoom = min(cible, self.zoom + pas)
        else:
            self.zoom = max(cible, self.zoom - pas)
        # La partie du monde affichée se resserre autour du point visé.
        part = (self.zoom - 1) / (ZOOM_MAX - 1)
        cx = LARGEUR / 2 + (point[0] - LARGEUR / 2) * part
        cy = HAUTEUR / 2 + (point[1] - HAUTEUR / 2) * part
        largeur, hauteur = LARGEUR / self.zoom, HAUTEUR / self.zoom
        self.vue = (cx - largeur / 2, cy - hauteur / 2, largeur, hauteur)

    def vers_ecran(self, point):
        """Transforme un point du monde en point de l'écran."""
        return ((point[0] - self.vue[0]) * self.zoom, (point[1] - self.vue[1]) * self.zoom)

    def zone_visible(self):
        """Partie du décor affichée à l'écran, en pixels entiers."""
        x, y, largeur, hauteur = self.vue
        x0, y0 = max(0, round(x)), max(0, round(y))
        x1, y1 = min(LARGEUR, round(x + largeur)), min(HAUTEUR, round(y + hauteur))
        return pygame.Rect(x0, y0, x1 - x0, y1 - y0)

    def creer_masque(self):
        """Noir autour d'un cercle, avec le réticule et ses graduations."""
        masque = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
        masque.fill((0, 0, 0, 235))
        centre = (LARGEUR // 2, HAUTEUR // 2)
        pygame.draw.circle(masque, (0, 0, 0, 0), centre, RAYON_LUNETTE)
        pygame.draw.circle(masque, CYAN, centre, RAYON_LUNETTE, 3)
        pygame.draw.line(masque, NOIR, (centre[0] - RAYON_LUNETTE, centre[1]),
                         (centre[0] + RAYON_LUNETTE, centre[1]), 1)
        pygame.draw.line(masque, NOIR, (centre[0], centre[1] - RAYON_LUNETTE),
                         (centre[0], centre[1] + RAYON_LUNETTE), 1)
        for graduation in range(1, 8):  # une graduation tous les 10 pixels du monde
            decalage = graduation * 10 * ZOOM_MAX
            pygame.draw.circle(masque, NOIR, (centre[0], centre[1] + decalage), 3)
            pygame.draw.circle(masque, NOIR, (centre[0] - decalage, centre[1]), 2)
            pygame.draw.circle(masque, NOIR, (centre[0] + decalage, centre[1]), 2)
        pygame.draw.circle(masque, ORANGE, centre, 2)
        return masque

    def dessiner(self, ecran):
        """Affiche le masque, agrandi pendant la transition du zoom."""
        if self.zoom <= 1.0:
            return
        part = (self.zoom - 1) / (ZOOM_MAX - 1)
        if part < 1:
            taille = (int(LARGEUR * part), int(HAUTEUR * part))
            image = pygame.transform.smoothscale(self.masque, taille)
            ecran.blit(image, ((LARGEUR - taille[0]) // 2, (HAUTEUR - taille[1]) // 2))
        else:
            ecran.blit(self.masque, (0, 0))

"""Trajectoire simplifiee des balles : distance, gravite et vent."""

from config import GRAVITE, POUSSEE_VENT, VITESSE_BALLE


class Balle:
    """Balle en vol : elle avance, derive avec le vent et tombe."""

    def __init__(self, x, y, vent):
        self.x = x
        self.y = y
        self.px = x             # position precedente, pour dessiner la trainee
        self.py = y
        self.z = 0.0            # distance deja parcourue, en metres
        self.vx = 0.0           # vitesse de derive, en pixels par seconde
        self.vy = 0.0
        self.vent = vent

    def avancer(self, dt):
        """Fait avancer la balle de dt secondes ; renvoie la distance parcourue."""
        self.px, self.py = self.x, self.y
        self.z += VITESSE_BALLE * dt
        # Position = vitesse x temps + moitie de l'acceleration x temps au carre :
        # la trajectoire reste exacte quel que soit le nombre d'images par seconde.
        self.x += self.vx * dt + 0.5 * self.vent * POUSSEE_VENT * dt ** 2
        self.y += self.vy * dt + 0.5 * GRAVITE * dt ** 2
        self.vx += self.vent * POUSSEE_VENT * dt
        self.vy += GRAVITE * dt
        return self.z


def impact_prevu(point, distance, vent):
    """Point d'arrivee d'une balle tiree vers une cible situee a cette distance."""
    temps = distance / VITESSE_BALLE
    derive = 0.5 * vent * POUSSEE_VENT * temps ** 2
    chute = 0.5 * GRAVITE * temps ** 2
    return point[0] + derive, point[1] + chute

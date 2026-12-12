"""Une mission en cours : cibles, chrono, munitions, score et effets."""

import math
import random

import pygame

from balistique import Balle, impact_prevu
from cibles import creer_cible
from config import BLANC, CHARGEUR, CYAN, DUREE_EFFET, DUREE_RECHARGEMENT, GRIS, ORANGE
from interface import texte
from missions import DIFFICULTES, points


class Partie:
    """Tout ce qui change pendant une mission."""

    def __init__(self, mission, difficulte, audio):
        """Prépare une mission : ses cibles, son vent et son chrono."""
        self.mission = mission
        self.reglages = DIFFICULTES[difficulte]
        self.audio = audio
        self.vent = round(random.uniform(*mission["vent"]) * self.reglages["vent"], 1)
        self.temps = mission["temps"] * self.reglages["temps"]
        self.temps_total = self.temps
        self.objectif = mission["objectif"]
        self.cibles = sorted((creer_cible(*spec) for spec in mission["cibles"]),
                             key=lambda cible: cible.distance)
        self.portee = max(cible.distance for cible in self.cibles) + 50
        self.balles = []
        self.effets = []
        self.munitions = CHARGEUR
        self.rechargement = 0.0
        self.touches = 0
        self.score = 0
        self.finie = False
        self.reussie = False

    def mettre_a_jour(self, dt):
        """Fait avancer la mission de dt secondes."""
        for cible in self.cibles:
            cible.mettre_a_jour(dt)
        if self.rechargement > 0:
            self.rechargement -= dt
            if self.rechargement <= 0:
                self.munitions = CHARGEUR
                self.audio.jouer("recharge")
        self.avancer_balles(dt)
        for effet in self.effets:
            effet["age"] += dt
        self.effets = [effet for effet in self.effets if effet["age"] < DUREE_EFFET]
        self.temps -= dt
        self.finie = self.temps <= 0 or self.touches >= self.objectif
        self.reussie = self.touches >= self.objectif

    def tirer(self, position):
        """Tire une balle vers le point visé, si le chargeur n'est pas vide."""
        if self.finie or self.rechargement > 0:
            return
        if self.munitions == 0:
            self.recharger()
            return
        self.munitions -= 1
        self.audio.jouer("tir")
        self.balles.append(Balle(position[0], position[1], self.vent))

    def recharger(self):
        """Lance le rechargement, sauf s'il est déjà en cours ou le chargeur plein."""
        if self.rechargement <= 0 and self.munitions < CHARGEUR:
            self.rechargement = DUREE_RECHARGEMENT

    def avancer_balles(self, dt):
        """Fait avancer chaque balle et regarde si elle rencontre une cible."""
        for balle in self.balles[:]:
            avant = balle.z
            apres = balle.avancer(dt)
            for cible in self.cibles:
                if not cible.touchee and avant < cible.distance <= apres:
                    # La balle a franchi la distance de la cible pendant cette image :
                    # on calcule sa position exacte à ce moment-là.
                    part = (cible.distance - avant) / (apres - avant)
                    x = balle.px + (balle.x - balle.px) * part
                    y = balle.py + (balle.y - balle.py) * part
                    zone = cible.toucher(x, y)
                    if zone:
                        self.toucher(cible, zone, (x, y))
                        self.balles.remove(balle)
                        break
            else:
                if apres >= self.portee:
                    self.effets.append({"x": balle.x, "y": balle.y, "age": 0.0,
                                        "texte": "", "couleur": GRIS})
                    self.balles.remove(balle)

    def toucher(self, cible, zone, point):
        """Valide une cible touchée : compteur, score et effet."""
        cible.touchee = True
        self.touches += 1
        gain = points(zone, cible.distance)
        self.score += gain
        self.effets.append({"x": point[0], "y": point[1], "age": 0.0, "texte": f"+{gain}",
                            "couleur": ORANGE if zone == "centre" else CYAN})
        self.audio.jouer("centre" if zone == "centre" else "impact")

    def distance_visee(self, position):
        """Distance de la cible la plus proche du réticule, ou None s'il n'y en a pas."""
        meilleure, ecart_min = None, None
        for cible in self.cibles:
            if cible.touchee:
                continue
            ecart = math.hypot(cible.x - position[0], cible.y - position[1])
            if ecart < cible.rayon * 2 + 20 and (ecart_min is None or ecart < ecart_min):
                meilleure, ecart_min = cible, ecart
        return meilleure.distance if meilleure else None

    def score_final(self):
        """Score de fin : les points, plus 10 par seconde restante si la mission est réussie."""
        return self.score + (round(max(self.temps, 0)) * 10 if self.reussie else 0)

    def dessiner(self, ecran, lunette, position):
        """Dessine les cibles, les balles en vol et les effets d'impact."""
        for cible in self.cibles:
            cible.dessiner(ecran, lunette)
        for balle in self.balles:
            x, y = lunette.vers_ecran((balle.x, balle.y))
            px, py = lunette.vers_ecran((balle.px, balle.py))
            pygame.draw.line(ecran, BLANC, (px, py), (x, y), 2)
            pygame.draw.circle(ecran, BLANC, (int(x), int(y)), max(2, round(2 * lunette.zoom)))
        for effet in self.effets:
            x, y = lunette.vers_ecran((effet["x"], effet["y"]))
            rayon = int((6 + effet["age"] * 90) * lunette.zoom)
            pygame.draw.circle(ecran, effet["couleur"], (int(x), int(y)), rayon, 2)
            if effet["texte"]:
                texte(ecran, effet["texte"], (x, y - 34 - effet["age"] * 70), 22,
                      effet["couleur"], gras=True)
        if self.reglages["aide"]:
            distance = self.distance_visee(position)
            if distance:
                x, y = lunette.vers_ecran(impact_prevu(position, distance, self.vent))
                pygame.draw.circle(ecran, CYAN, (int(x), int(y)), 6, 1)

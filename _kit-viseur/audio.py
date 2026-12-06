"""Sons et musique. Le jeu reste muet si l'ordinateur n'a pas de sortie audio."""

from pathlib import Path

import pygame

from config import VOLUME_EFFETS, VOLUME_MUSIQUE

DOSSIER = Path(__file__).parent / "assets" / "sons"
EFFETS = ["tir", "impact", "centre", "recharge", "clic", "medaille"]


class Audio:
    """Charge les sons une fois, règle les volumes et joue les effets."""

    def __init__(self, musique=VOLUME_MUSIQUE, effets=VOLUME_EFFETS):
        self.actif = False
        self.sons = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            for nom in EFFETS:
                self.sons[nom] = pygame.mixer.Sound(str(DOSSIER / f"{nom}.wav"))
            pygame.mixer.music.load(str(DOSSIER / "musique.wav"))
            self.actif = True
        except (pygame.error, OSError) as erreur:
            print("Audio désactivé :", erreur)
        self.regler(musique, effets)

    def regler(self, musique, effets):
        """Applique les volumes choisis."""
        if not self.actif:
            return
        pygame.mixer.music.set_volume(musique)
        for son in self.sons.values():
            son.set_volume(effets)

    def jouer(self, nom):
        """Joue un effet sonore."""
        if self.actif:
            self.sons[nom].play()

    def lancer_musique(self):
        """Démarre la musique, qui tourne en boucle."""
        if self.actif:
            pygame.mixer.music.play(-1)

"""Point d'entree du jeu : la boucle principale et les commandes.

Version minimale de l'etape 1 : la fenetre s'ouvre, la boucle tourne,
Echap ou la fermeture de la fenetre quitte le jeu.
"""
import pygame

from config import FOND, FPS, HAUTEUR, LARGEUR, TITRE


class Jeu:
    """Regroupe tout ce qui compose le jeu."""

    def __init__(self):
        """Prepare la fenetre et tous les objets du jeu."""
        pygame.init()
        self.ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
        pygame.display.set_caption(TITRE)
        self.horloge = pygame.time.Clock()
        self.actif = True

    def executer(self):
        """Boucle principale : evenements, mise a jour, affichage, cadence."""
        while self.actif:
            self.horloge.tick(FPS)
            self.gerer_evenements()
            self.mettre_a_jour()
            self.dessiner()

    def gerer_evenements(self):
        """Un clic sur la croix ou Echap quitte le jeu."""
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.actif = False
            elif evenement.type == pygame.KEYDOWN and evenement.key == pygame.K_ESCAPE:
                self.actif = False

    def mettre_a_jour(self):
        """Logique du jeu : rien a faire a l'etape 1."""

    def dessiner(self):
        """Efface l'ecran avec la couleur de fond puis presente l'image."""
        self.ecran.fill(FOND)
        pygame.display.flip()


if __name__ == "__main__":
    Jeu().executer()
    pygame.quit()

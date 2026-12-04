"""Ce qui s'affiche par-dessus le jeu : textes, menus, HUD et bilan."""

from pathlib import Path

import pygame

from config import BLANC, CHARGEUR, CYAN, GRIS, HAUTEUR, LARGEUR, ORANGE, SOUFFLE_MAX
from missions import medaille

POLICES = Path(__file__).parent / "assets" / "polices"
MEDAILLES = [("Bronze", (205, 127, 50)), ("Argent", (192, 192, 192)), ("Or", (255, 215, 0))]
GRIS_FONCE = (48, 62, 82)
_cache = {}


def police(taille, gras=False):
    """Police Inter de cette taille, chargée une seule fois."""
    cle = (taille, gras)
    if cle not in _cache:
        try:
            chemin = POLICES / ("inter-bold.ttf" if gras else "inter-regular.ttf")
            _cache[cle] = pygame.font.Font(str(chemin), taille)
        except OSError:  # fichier introuvable : police par défaut de Pygame
            _cache[cle] = pygame.font.Font(None, taille)
    return _cache[cle]


def texte(ecran, message, position, taille=24, couleur=BLANC, gras=False, ancre="centre"):
    """Affiche un texte ; l'ancre est 'centre', 'gauche' ou 'droite'."""
    image = police(taille, gras).render(message, True, couleur)
    x, y = position
    if ancre == "centre":
        x -= image.get_width() / 2
    elif ancre == "droite":
        x -= image.get_width()
    ecran.blit(image, (x, y - image.get_height() / 2))


def nombre_fr(valeur, decimales=1):
    """Écrit un nombre avec une virgule, comme en français."""
    return f"{valeur:.{decimales}f}".replace(".", ",")


def fleche(ecran, x, y, longueur, couleur):
    """Dessine une flèche horizontale ; une longueur positive pointe vers la droite."""
    pygame.draw.line(ecran, couleur, (x, y), (x + longueur, y), 3)
    sens = 1 if longueur > 0 else -1
    pygame.draw.polygon(ecran, couleur, [(x + longueur, y - 7),
                                         (x + longueur + 10 * sens, y),
                                         (x + longueur, y + 7)])


class Menu:
    """Menu au clavier : flèches pour choisir, Entrée pour valider."""

    def __init__(self, titre, options, choix=0, sous_titre=""):
        self.titre = titre
        self.options = options      # (texte, action) ou (texte, action, True) si réglable
        self.choix = choix
        self.sous_titre = sous_titre

    def gerer(self, evenement):
        """Réagit à une touche ; renvoie True si le menu l'a utilisée."""
        if evenement.type != pygame.KEYDOWN:
            return False
        option = self.options[self.choix]
        if evenement.key == pygame.K_UP:
            self.choix = (self.choix - 1) % len(self.options)
        elif evenement.key == pygame.K_DOWN:
            self.choix = (self.choix + 1) % len(self.options)
        elif evenement.key == pygame.K_RETURN and len(option) == 2:
            option[1]()
        elif evenement.key in (pygame.K_LEFT, pygame.K_RIGHT) and len(option) == 3:
            option[1](-1 if evenement.key == pygame.K_LEFT else 1)
        else:
            return False
        return True

    def dessiner(self, ecran, y=None):
        """Affiche le titre et les options ; l'option choisie est en cyan."""
        y = HAUTEUR * 0.3 if y is None else y
        texte(ecran, self.titre, (LARGEUR / 2, y), 46, BLANC, gras=True)
        texte(ecran, self.sous_titre, (LARGEUR / 2, y + 50), 20, GRIS)
        for numero, option in enumerate(self.options):
            ligne = y + 112 + numero * 44
            choisie = numero == self.choix
            texte(ecran, option[0], (LARGEUR / 2 - 150, ligne), 26,
                  CYAN if choisie else GRIS, ancre="gauche")
            if choisie:
                pygame.draw.polygon(ecran, CYAN, [(LARGEUR / 2 - 178, ligne - 8),
                                                  (LARGEUR / 2 - 166, ligne),
                                                  (LARGEUR / 2 - 178, ligne + 8)])


def afficher_hud(ecran, partie, viseur, position):
    """Affiche les informations de la mission en cours."""
    # En haut : mission, chrono et score.
    texte(ecran, partie.mission["nom"], (24, 30), 24, BLANC, gras=True, ancre="gauche")
    texte(ecran, f"Cibles : {partie.touches} / {partie.objectif}", (24, 62), 20, GRIS,
          ancre="gauche")
    minutes, secondes = divmod(max(0, int(partie.temps)), 60)
    texte(ecran, f"{minutes}:{secondes:02d}", (LARGEUR / 2, 34), 36, BLANC, gras=True)
    texte(ecran, f"Score : {partie.score}", (LARGEUR - 24, 30), 24, BLANC, gras=True,
          ancre="droite")
    if partie.temps_total - partie.temps < 6:  # la consigne s'affiche six secondes
        texte(ecran, partie.mission["consigne"], (LARGEUR / 2, 84), 20, CYAN)
    # En bas à gauche : les munitions du chargeur.
    for numero in range(CHARGEUR):
        couleur = ORANGE if numero < partie.munitions else GRIS_FONCE
        pygame.draw.rect(ecran, couleur, (24 + numero * 22, HAUTEUR - 46, 14, 28), border_radius=3)
    if partie.rechargement > 0:
        texte(ecran, "Rechargement...", (24 + CHARGEUR * 22 + 10, HAUTEUR - 32), 18, ORANGE,
              ancre="gauche")
    # En bas à droite : le vent et la distance de la cible visée.
    vent = partie.vent
    distance = partie.distance_visee(position)
    texte(ecran, f"Distance : {distance or '--'} m", (LARGEUR - 24, HAUTEUR - 78), 20, BLANC,
          ancre="droite")
    texte(ecran, f"Vent : {nombre_fr(abs(vent))} m/s", (LARGEUR - 24, HAUTEUR - 48), 20, BLANC,
          ancre="droite")
    if vent:
        fleche(ecran, LARGEUR - 196, HAUTEUR - 48, vent * 7, CYAN)
    # En bas au centre : le souffle disponible pour stabiliser la visée.
    largeur = 180
    x = LARGEUR / 2 - largeur / 2
    pygame.draw.rect(ecran, GRIS_FONCE, (x, HAUTEUR - 44, largeur, 8), border_radius=4)
    pygame.draw.rect(ecran, ORANGE if viseur.essouffle else CYAN,
                     (x, HAUTEUR - 44, largeur * viseur.souffle / SOUFFLE_MAX, 8), border_radius=4)
    aides = "Clic : tirer · Clic droit : lunette · Maj : souffle · R : recharger · Échap : pause"
    texte(ecran, aides, (LARGEUR / 2, HAUTEUR - 18), 15, GRIS)


def afficher_resultat(ecran, partie, nouveau_record):
    """Affiche le bilan de la mission : score et médailles."""
    reussie = partie.reussie
    score = partie.score_final()
    texte(ecran, "Mission réussie !" if reussie else "Temps écoulé", (LARGEUR / 2, 110), 48,
          CYAN if reussie else ORANGE, gras=True)
    texte(ecran, f"Cibles : {partie.touches} / {partie.objectif}", (LARGEUR / 2, 172), 24, GRIS)
    texte(ecran, f"Score : {score:,}".replace(",", " "), (LARGEUR / 2, 228), 40, BLANC, gras=True)
    for rang, (nom, couleur) in enumerate(MEDAILLES):
        x = LARGEUR / 2 + (rang - 1) * 76
        obtenue = medaille(score, partie.mission) > rang
        pygame.draw.circle(ecran, couleur if obtenue else GRIS_FONCE, (x, 310), 28)
        texte(ecran, nom, (x, 356), 18, couleur if obtenue else GRIS_FONCE)
    if nouveau_record:
        texte(ecran, "Nouveau record !", (LARGEUR / 2, 404), 26, ORANGE, gras=True)

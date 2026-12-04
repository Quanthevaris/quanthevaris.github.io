"""Reglages communs a tout le jeu : fenetre, couleurs, physique et regles."""

# --- Fenetre ---
LARGEUR, HAUTEUR = 1280, 720
FPS = 60
TITRE = "Dans le viseur"

# --- Couleurs (rouge, vert, bleu) ---
FOND = (7, 13, 25)
NOIR = (0, 0, 0)
BLANC = (241, 247, 253)
GRIS = (161, 177, 198)
CYAN = (0, 210, 255)
ORANGE = (255, 138, 43)

# --- Physique ---
VITESSE_BALLE = 900.0      # metres par seconde, echelle du jeu
GRAVITE = 460.0            # pixels par seconde au carre
POUSSEE_VENT = 26.0       # effet du vent sur la derive
CHARGEUR = 5

# --- Reglages des missions ---
DUREE_SOUFFLE = 4.0
ZOOM_MAX = 3.0

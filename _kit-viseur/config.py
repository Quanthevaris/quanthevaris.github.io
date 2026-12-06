"""Réglages communs à tout le jeu : fenêtre, couleurs, physique et règles."""

# --- Fenêtre ---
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

# --- Décor ---
CIEL_HAUT = (3, 8, 20)
CIEL_BAS = (20, 42, 76)
ETOILE = (214, 228, 248)
LUNE = (232, 240, 252)
VILLE = (9, 17, 32)
FENETRE = (0, 150, 190)
HORIZON = 370
SOL_DEPART = 690
SOL_PENTE = 0.8
SOL_PROCHE = (10, 20, 36)
SOL_LOIN = (24, 46, 78)
LIGNE_SOL = (44, 74, 112)

# --- Lunette ---
RAYON_LUNETTE = 300
ZOOM_MAX = 3.0
VITESSE_ZOOM = 6.0

# --- Précision ---
SENSIBILITE = 1.0
SOUFFLE_MAX = 4.0

# --- Cibles ---
TAILLE_CIBLE = 3000
DUREE_CHUTE = 0.6

# --- Tir ---
CHARGEUR = 5
DUREE_RECHARGEMENT = 1.5

# --- Balistique ---
VITESSE_BALLE = 800
GRAVITE = 440
POUSSEE_VENT = 70
DUREE_EFFET = 0.7

# --- Difficulté ---
DIFFICULTE = "normal"

# --- Sons ---
VOLUME_MUSIQUE = 0.5
VOLUME_EFFETS = 0.8


def sol(distance):
    """Ordonnée (y) du sol à une distance donnée, en mètres."""
    return SOL_DEPART - distance * SOL_PENTE

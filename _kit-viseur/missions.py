"""Données des missions, niveaux de difficulté et calcul du score."""

# Chaque cible est décrite par (genre, distance en mètres, vitesse en pixels par seconde).
MISSIONS = [
    {
        "nom": "Premiers tirs",
        "consigne": "Six cibles fixes, sans vent. Prends tes marques.",
        "temps": 60,
        "vent": (0.0, 0.0),
        "objectif": 6,
        "cibles": [("fixe", 100, 0), ("fixe", 150, 0), ("fixe", 200, 0),
                   ("fixe", 250, 0), ("fixe", 300, 0), ("fixe", 350, 0)],
        "medailles": [700, 1100, 1500],
    },
    {
        "nom": "Vent de travers",
        "consigne": "Le vent pousse tes balles. Vise à contresens.",
        "temps": 75,
        "vent": (2.0, 4.0),
        "objectif": 6,
        "cibles": [("fixe", 120, 0), ("fixe", 180, 0), ("mobile", 150, 60), ("fixe", 240, 0),
                   ("mobile", 220, 80), ("fixe", 300, 0), ("mobile", 280, 50), ("fixe", 350, 0)],
        "medailles": [800, 1300, 1800],
    },
    {
        "nom": "Escadrille",
        "consigne": "Les drones traversent le terrain. Anticipe leur mouvement.",
        "temps": 90,
        "vent": (2.0, 5.0),
        "objectif": 8,
        "cibles": [("mobile", 120, 90), ("mobile", 150, 110), ("fixe", 200, 0),
                   ("mobile", 180, 70), ("mobile", 220, 100), ("mobile", 250, 60),
                   ("fixe", 280, 0), ("mobile", 300, 90), ("mobile", 330, 70), ("fixe", 350, 0)],
        "medailles": [1000, 1600, 2200],
    },
    {
        "nom": "Longue portée",
        "consigne": "Toutes les cibles sont à plus de 250 m. Corrige la chute.",
        "temps": 80,
        "vent": (1.0, 4.0),
        "objectif": 6,
        "cibles": [("fixe", 250, 0), ("fixe", 280, 0), ("mobile", 260, 50), ("fixe", 300, 0),
                   ("fixe", 320, 0), ("mobile", 300, 60), ("fixe", 350, 0), ("mobile", 340, 45)],
        "medailles": [900, 1400, 1900],
    },
    {
        "nom": "Tempête",
        "consigne": "Vent fort et cibles rapides. Chaque tir compte.",
        "temps": 100,
        "vent": (5.0, 8.0),
        "objectif": 9,
        "cibles": [("fixe", 100, 0), ("mobile", 120, 100), ("fixe", 160, 0), ("mobile", 180, 120),
                   ("fixe", 220, 0), ("mobile", 240, 90), ("fixe", 280, 0), ("mobile", 300, 110),
                   ("fixe", 330, 0), ("mobile", 340, 80), ("fixe", 350, 0), ("mobile", 200, 130)],
        "medailles": [1100, 1700, 2300],
    },
]


def points(zone, distance):
    """Points gagnés en touchant une cible : plus elle est loin, plus elle rapporte."""
    base = 100 if zone == "centre" else 50
    return round(base * (1 + distance / 200))


def medaille(score, mission):
    """Médaille obtenue : 0 (aucune), 1 (bronze), 2 (argent) ou 3 (or)."""
    return sum(score >= seuil for seuil in mission["medailles"])


# Balancement en pixels, vent et temps multipliés, aide à la visée activée ou non.
DIFFICULTES = {
    "facile": {"balancement": 3.0, "vent": 0.6, "temps": 1.3, "aide": True},
    "normal": {"balancement": 6.0, "vent": 1.0, "temps": 1.0, "aide": False},
    "difficile": {"balancement": 10.0, "vent": 1.4, "temps": 0.8, "aide": False},
}

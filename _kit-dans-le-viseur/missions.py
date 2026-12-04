"""Donnees des missions, niveaux de difficulte et calcul du score."""

# Chaque cible est decrite par (genre, distance en metres, vitesse en pixels par seconde).
MISSIONS = [
    {
        "nom": "Premiers tirs",
        "consigne": "Six cibles fixes, sans vent. Prends tes marques.",
        "temps": 60,
        "vent": (0.0, 0.0),
        "objectif": 6,
        "medailles": [700, 1100, 1500],
    },
    {
        "nom": "Vent de travers",
        "consigne": "Le vent pousse tes balles. Vise a contresens.",
        "temps": 75,
        "vent": (2.0, 4.0),
        "objectif": 6,
        "medailles": [800, 1300, 1800],
    },
    {
        "nom": "Escadrille",
        "consigne": "Les drones traversent le terrain. Anticipe leur mouvement.",
        "temps": 90,
        "vent": (2.0, 5.0),
        "objectif": 8,
        "medailles": [1000, 1600, 2200],
    },
    {
        "nom": "Longue portee",
        "consigne": "Toutes les cibles sont a plus de 250 m. Corrige la chute.",
        "temps": 80,
        "vent": (1.0, 4.0),
        "objectif": 6,
        "medailles": [900, 1400, 1900],
    },
    {
        "nom": "Tempete",
        "consigne": "Vent fort et cibles rapides. Chaque tir compte.",
        "temps": 100,
        "vent": (5.0, 8.0),
        "objectif": 9,
        "medailles": [1100, 1700, 2300],
    },
]

DIFFICULTES = {
    "facile": {"balancement": 3.0, "vent": 0.6, "temps": 1.3, "aide": True},
    "normal": {"balancement": 6.0, "vent": 1.0, "temps": 1.0, "aide": False},
    "difficile": {"balancement": 10.0, "vent": 1.4, "temps": 0.8, "aide": False},
}


def points(zone, distance):
    """Points gagnes en touchant une cible : plus elle est loin, plus elle rapporte."""
    base = 100 if zone == "centre" else 50
    return round(base * (1 + distance / 200))


def medaille(score, mission):
    """Medaille obtenue : 0 (aucune), 1 (bronze), 2 (argent) ou 3 (or)."""
    return sum(score >= seuil for seuil in mission["medailles"])

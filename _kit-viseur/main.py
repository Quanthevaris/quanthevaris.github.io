"""Point d'entrée du jeu : la boucle principale et les commandes."""

import pygame

from audio import Audio
from config import FOND, FPS, HAUTEUR, LARGEUR, TITRE
from decor import creer_decor
from interface import Menu, afficher_hud, afficher_resultat, nombre_fr
from missions import DIFFICULTES, MISSIONS
from partie import Partie
from sauvegarde import ajouter_record, charger, enregistrer
from viseur import Lunette, Viseur

MAJ = (pygame.K_LSHIFT, pygame.K_RSHIFT)
REGLAGES = [("volume_musique", "Volume musique"), ("volume_effets", "Volume effets"),
            ("sensibilite", "Sensibilité"), ("difficulte", "Difficulté"),
            ("plein_ecran", "Plein écran")]


class Jeu:
    """Regroupe tout ce qui compose le jeu."""

    def __init__(self):
        """Prépare la fenêtre et tous les objets du jeu."""
        pygame.init()
        self.ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
        pygame.display.set_caption(TITRE)
        self.horloge = pygame.time.Clock()
        self.actif = True
        self.decor = creer_decor()
        self.viseur = Viseur()
        pygame.mouse.set_visible(False)
        self.lunette = Lunette()
        self.apnee = False
        self.partie = None
        self.numero_mission = 0
        self.etat = "menu"
        self.menu = self.menu_principal()
        self.voile_noir = pygame.Surface((LARGEUR, HAUTEUR))
        self.curseur(False)
        self.audio = Audio()
        self.audio.lancer_musique()
        self.donnees = charger()
        self.nouveau_record = False
        self.decor_1x = pygame.transform.smoothscale(self.decor, (LARGEUR, HAUTEUR))

    def executer(self):
        """Boucle principale : événements, mise à jour, affichage, cadence."""
        while self.actif:
            dt = self.horloge.tick(FPS) / 1000
            self.gerer_evenements()
            self.mettre_a_jour(dt)
            self.dessiner()
            pygame.display.flip()

    def gerer_evenements(self):
        """Lit les événements et les envoie à l'écran affiché."""
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                self.actif = False
            elif self.etat == "jeu":
                self.evenement_jeu(evenement)
            elif self.menu.gerer(evenement):
                self.audio.jouer("clic")

    def evenement_jeu(self, evenement):
        """Commandes pendant une mission."""
        if evenement.type == pygame.MOUSEMOTION:
            self.viseur.deplacer(evenement.rel, self.donnees["parametres"]["sensibilite"],
                                 self.lunette.zoom)
        elif evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 3:
            self.lunette.basculer()
        elif evenement.type == pygame.KEYDOWN and evenement.key in MAJ:
            self.apnee = True
        elif evenement.type == pygame.KEYUP and evenement.key in MAJ:
            self.apnee = False
        elif evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
            self.partie.tirer(self.position_visee())
        elif evenement.type == pygame.KEYDOWN and evenement.key == pygame.K_r:
            self.partie.recharger()
        elif evenement.type == pygame.KEYDOWN and evenement.key == pygame.K_ESCAPE:
            self.etat = "pause"
            self.menu = self.menu_pause()
            self.curseur(False)

    def position_visee(self):
        """Point réellement visé : la visée plus le balancement."""
        return self.viseur.position(self.partie.reglages["balancement"])

    def mettre_a_jour(self, dt):
        """Fait avancer le jeu de dt secondes."""
        if self.etat != "jeu":  # dans les menus, la mission reste figée
            return
        self.viseur.mettre_a_jour(dt, self.apnee)
        position = self.position_visee()
        self.lunette.mettre_a_jour(dt, position)
        self.partie.mettre_a_jour(dt)
        if self.partie.finie:
            self.terminer_mission()

    def dessiner(self):
        """Dessine l'écran affiché."""
        if self.etat == "jeu":
            self.dessiner_jeu()
            afficher_hud(self.ecran, self.partie, self.viseur, self.position_visee())
        elif self.etat == "pause":
            self.dessiner_jeu()
            afficher_hud(self.ecran, self.partie, self.viseur, self.position_visee())
            self.voile(150)
            self.menu.dessiner(self.ecran)
        elif self.etat == "resultat":
            self.dessiner_jeu()
            self.voile(200)
            afficher_resultat(self.ecran, self.partie, self.nouveau_record)
            self.menu.dessiner(self.ecran, 468)
        else:
            self.dessiner_decor()
            self.voile(140)
            self.menu.dessiner(self.ecran)

    def dessiner_jeu(self):
        """Dessine la mission : le monde, puis la lunette ou le réticule."""
        self.dessiner_decor()
        self.partie.dessiner(self.ecran, self.lunette, self.position_visee())
        if self.lunette.zoom > 1:
            self.lunette.dessiner(self.ecran)
        else:
            self.viseur.dessiner(self.ecran, self.position_visee())

    def dessiner_decor(self):
        """Affiche la partie du décor visible, agrandie par le zoom."""
        self.ecran.fill(FOND)
        zoom = self.lunette.zoom
        zone = self.lunette.zone_visible()
        decalage = (round((zone.x - self.lunette.vue[0]) * zoom),
                    round((zone.y - self.lunette.vue[1]) * zoom))
        if zoom == 1:  # sans zoom, le décor est déjà à la bonne taille
            self.ecran.blit(self.decor_1x, (0, 0))
        else:
            image = pygame.transform.smoothscale(self.decor.subsurface(zone),
                                                 (round(zone.w * zoom), round(zone.h * zoom)))
            self.ecran.blit(image, decalage)

    def voile(self, opacite):
        """Assombrit l'écran avec un voile noir plus ou moins opaque."""
        self.voile_noir.set_alpha(opacite)
        self.ecran.blit(self.voile_noir, (0, 0))

    def curseur(self, capture):
        """Capture et cache la souris pendant le jeu ; la libère dans les menus."""
        pygame.mouse.set_visible(not capture)
        pygame.event.set_grab(capture)

    def menu_principal(self):
        """Menu affiché au lancement."""
        return Menu("DANS LE VISEUR", [
            ("Jouer", self.ouvrir_missions),
            ("Paramètres", self.ouvrir_parametres),
            ("Quitter", self.quitter),
        ], sous_titre="Apprends à créer ton jeu de sniper")

    def menu_pause(self):
        """Menu affiché quand on appuie sur Échap pendant une mission."""
        return Menu("PAUSE", [
            ("Reprendre", self.reprendre),
            ("Recommencer", self.rejouer),
            ("Quitter la mission", self.ouvrir_missions),
        ])

    def menu_resultat(self):
        """Options affichées à la fin d'une mission."""
        return Menu("BILAN", [
            ("Rejouer", self.rejouer),
            ("Missions", self.ouvrir_missions),
            ("Menu principal", self.ouvrir_menu),
        ])

    def menu_missions(self):
        """Liste des missions ; les suivantes se débloquent en réussissant."""
        options = []
        for numero, mission in enumerate(MISSIONS):
            if self.debloquee(numero):
                record = self.donnees["records"].get(str(numero), 0)
                options.append((f"{numero + 1}. {mission['nom']}  ·  record : {record}",
                                lambda n=numero: self.lancer_mission(n)))
            else:
                options.append((f"{numero + 1}. {mission['nom']}  ·  verrouillée", lambda: None))
        options.append(("Retour", self.ouvrir_menu))
        return Menu("MISSIONS", options)

    def debloquee(self, numero):
        """Une mission est débloquée si la précédente a été réussie."""
        return numero == 0 or str(numero - 1) in self.donnees["records"]

    def ouvrir_menu(self):
        """Revient au menu principal."""
        self.etat = "menu"
        self.menu = self.menu_principal()
        self.curseur(False)

    def ouvrir_missions(self):
        """Affiche la liste des missions."""
        self.etat = "missions"
        self.menu = self.menu_missions()
        self.curseur(False)

    def ouvrir_parametres(self):
        """Affiche le menu des réglages."""
        self.etat = "parametres"
        self.menu = self.menu_parametres()

    def reprendre(self):
        """Quitte la pause et reprend la mission."""
        self.etat = "jeu"
        self.curseur(True)

    def rejouer(self):
        """Recommence la mission en cours."""
        self.lancer_mission(self.numero_mission)

    def quitter(self):
        """Ferme le jeu."""
        self.actif = False

    def lancer_mission(self, numero):
        """Démarre une mission : nouvelles cibles et viseur recentré."""
        self.numero_mission = numero
        self.partie = Partie(MISSIONS[numero], self.donnees["parametres"]["difficulte"], self.audio)
        self.viseur = Viseur()
        self.lunette = Lunette()
        self.etat = "jeu"
        self.curseur(True)
        self.audio.jouer("clic")

    def terminer_mission(self):
        """Affiche le bilan de la mission et enregistre le record."""
        self.etat = "resultat"
        self.curseur(False)
        self.partie.effets.clear()
        self.nouveau_record = self.partie.reussie and ajouter_record(
            self.donnees, self.numero_mission, self.partie.score_final())
        if self.nouveau_record:
            enregistrer(self.donnees)
            self.audio.jouer("medaille")
        self.menu = self.menu_resultat()

    def menu_parametres(self, choix=0):
        """Réglages du jeu, modifiables avec les flèches Gauche et Droite."""
        options = []
        for cle, libelle in REGLAGES:
            options.append((f"{libelle} : {self.afficher_reglage(cle)}",
                            lambda sens, c=cle: self.changer(c, sens), True))
        options.append(("Retour", self.ouvrir_menu))
        return Menu("PARAMÈTRES", options, choix)

    def afficher_reglage(self, cle):
        """Texte d'un réglage : un pourcentage, un nombre, un nom ou oui/non."""
        valeur = self.donnees["parametres"][cle]
        if cle in ("volume_musique", "volume_effets"):
            return f"{valeur:.0%}"
        if cle == "sensibilite":
            return nombre_fr(valeur)
        if cle == "plein_ecran":
            return "oui" if valeur else "non"
        return valeur

    def changer(self, cle, sens):
        """Modifie un paramètre d'un cran, puis l'enregistre et l'applique."""
        p = self.donnees["parametres"]
        if cle == "difficulte":
            noms = list(DIFFICULTES)
            p[cle] = noms[(noms.index(p[cle]) + sens) % len(noms)]
        elif cle == "plein_ecran":
            p[cle] = not p[cle]
        else:
            mini, maxi = (0.4, 2.0) if cle == "sensibilite" else (0.0, 1.0)
            p[cle] = round(min(max(p[cle] + sens * 0.1, mini), maxi), 1)
        enregistrer(self.donnees)
        self.audio.regler(p["volume_musique"], p["volume_effets"])
        self.appliquer_affichage()
        self.menu = self.menu_parametres(self.menu.choix)

    def appliquer_affichage(self):
        """Passe en plein écran ou en fenêtre selon le paramètre."""
        plein = self.donnees["parametres"]["plein_ecran"]
        drapeaux = (pygame.FULLSCREEN | pygame.SCALED) if plein else 0
        self.ecran = pygame.display.set_mode((LARGEUR, HAUTEUR), drapeaux)


if __name__ == "__main__":
    Jeu().executer()

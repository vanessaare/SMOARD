
import pygame
from display import BalanceDisplay


class Game:

    def __init__(self):

        pygame.init()

        self.width = 900
        self.height = 620

        self.screen = pygame.display.set_mode(
            (self.width, self.height)
        )

        pygame.display.set_caption("SMOARD")

        self.clock = pygame.time.Clock()
        self.display = BalanceDisplay(self.screen)

        # Spielparameter
        self.target_min = 45
        self.target_max = 55
        self.duration = 10

        # Testwerte
        self.left = 50
        self.right = 50

        # Spielzustand
        self.state = "MENU"
        self.elapsed = 0

        self.running = True

    # --------------------------------
    # Sensordaten
    # --------------------------------

    def update_sensors(self):

        self.right = 100 - self.left

        # Später kommen hier die FSR-Werte hinein.

    # --------------------------------
    # Balance überprüfen
    # --------------------------------

    def check_balance(self):

        return (
            self.target_min <= self.left <= self.target_max
            and
            self.target_min <= self.right <= self.target_max
        )

    # --------------------------------
    # Messung starten
    # --------------------------------

    def start_game(self):

        self.elapsed = 0
        self.state = "RUNNING"

    # --------------------------------
    # Messung abbrechen
    # --------------------------------

    def abort_game(self):

        self.elapsed = 0
        self.state = "WAITING"

    # --------------------------------
    # Neustart
    # --------------------------------

    def restart_game(self):

        self.elapsed = 0
        self.left = 50
        self.right = 50
        self.state = "WAITING"

    # --------------------------------
    # Zurück zum Menü
    # --------------------------------

    def back_to_menu(self):

        self.elapsed = 0
        self.left = 50
        self.right = 50
        self.state = "MENU"

    # --------------------------------
    # Spiellogik
    # --------------------------------

    def update_game(self, dt):

        if self.state != "RUNNING":
            return

        if self.check_balance():

            self.elapsed += dt

        else:

            self.elapsed = 0

        if self.elapsed >= self.duration:

            self.elapsed = self.duration
            self.state = "SUCCESS"

    # --------------------------------
    # Eingaben
    # --------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:

                    if self.state in ("MENU", "LEVEL2"):
                        self.running = False

                    elif self.state == "RUNNING":
                        self.abort_game()

                    else:
                        self.back_to_menu()

                if event.key == pygame.K_SPACE:

                    if self.state == "WAITING":
                        self.start_game()

                    elif self.state == "RUNNING":
                        self.abort_game()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

                if self.state == "MENU":

                    if self.display.level1_button.collidepoint(event.pos):
                        self.state = "WAITING"

                    elif self.display.level2_button.collidepoint(event.pos):
                        self.state = "LEVEL2"

                elif self.state == "LEVEL2":

                    if self.display.back_button.collidepoint(event.pos):
                        self.back_to_menu()

                elif self.state == "WAITING":

                    if self.display.start_button.collidepoint(event.pos):
                        self.start_game()

                    elif self.display.menu_button.collidepoint(event.pos):
                        self.back_to_menu()

                elif self.state == "RUNNING":

                    if self.display.abort_button.collidepoint(event.pos):
                        self.abort_game()

                elif self.state == "SUCCESS":

                    if self.display.restart_button.collidepoint(event.pos):
                        self.restart_game()

                    elif self.display.menu_button.collidepoint(event.pos):
                        self.back_to_menu()

    # --------------------------------
    # Hauptschleife
    # --------------------------------

    def run(self):

        while self.running:

            dt = self.clock.tick(60) / 1000

            self.handle_events()

            self.update_sensors()

            self.update_game(dt)

            if self.state == "MENU":

                self.display.draw_menu()

            elif self.state == "LEVEL2":

                self.display.draw_level2()

            else:

                progress = self.elapsed / self.duration

                self.display.draw(
                    self.left,
                    self.right,
                    progress,
                    self.elapsed,
                    self.duration,
                    self.state
                )

        pygame.quit()

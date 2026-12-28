import pygame
from sensor_data import SensorData

from levels.level1 import Level1
from levels.level2 import Level2
from display import BalanceDisplay


class Game:

    def __init__(self):

        pygame.init()

        self.screen = pygame.display.set_mode((900, 620))
        pygame.display.set_caption("SMOARD")

        self.clock = pygame.time.Clock()

        # Anzeige
        self.display = BalanceDisplay(self.screen)

        # Level erstellen
        self.level1 = Level1()
        self.level2 = Level2()

        self.current_level = None

        # Spielzustand
        self.state = "MENU"
        self.running = True

        # Sensorwerte
        self.sensor = SensorData()

        self.roll = 0.0
        self.pitch = 0.0
        self.valid = False

    # --------------------------------
    # LEVEL AUSWÄHLEN
    # --------------------------------

    def select_level(self, level_number):

        if level_number == 1:
            self.current_level = self.level1

        elif level_number == 2:
            self.current_level = self.level2

        self.state = "WAITING"

    # --------------------------------
    # LEVEL STARTEN
    # --------------------------------

    def start_game(self):
        if not self.valid:
            return

        self.current_level.start()
        self.state = "RUNNING"

    # --------------------------------
    # ZURÜCK ZUM MENÜ
    # --------------------------------

    def back_to_menu(self):

        if self.current_level == self.level2:
            self.level2.reset()

        self.current_level = None
        self.roll = 0.0
        self.pitch = 0.0
        self.state = "MENU"

    # --------------------------------
    # SENSORWERTE
    # --------------------------------

    def update_sensors(self, dt):
        self.roll, self.pitch, self.valid = self.sensor.read()

    # --------------------------------
    # SPIELLOGIK
    # --------------------------------

    def update_game(self, dt):

        if self.state != "RUNNING":
            return

        if not self.valid:
            self.current_level.reset()
            self.state = "WAITING"
            return

        self.current_level.update(
            self.roll,
            self.pitch,
            dt
        )

        if self.current_level.completed:
            self.state = "SUCCESS"

    # --------------------------------
    # LED-BAND
    # --------------------------------

    def update_led(self):

        if self.state == "SUCCESS":
            command = "F"

        elif self.state != "RUNNING":
            command = "B"

        elif self.current_level == self.level1:

            # Zeit läuft nur, solange das Board gerade ist
            command = "G" if self.level1.elapsed_time > 0 else "R"

        else:

            # Haltezeit läuft nur, solange das Ziel getroffen ist
            command = "G" if self.level2.hold_time > 0 else "B"

        self.sensor.set_led(command)

    # --------------------------------
    # EINGABEN
    # --------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:

                    if self.state == "MENU":
                        self.running = False
                    else:
                        self.back_to_menu()

            if event.type == pygame.MOUSEBUTTONDOWN:

                if event.button != 1:
                    continue

                # MENÜ
                if self.state == "MENU":

                    if self.display.level1_button.collidepoint(event.pos):
                        self.select_level(1)

                    elif self.display.level2_button.collidepoint(event.pos):
                        self.select_level(2)

                # LEVEL AUSGEWÄHLT, ABER NOCH NICHT GESTARTET
                elif self.state == "WAITING":

                    if self.display.start_button.collidepoint(event.pos):
                        self.start_game()

                    elif self.display.menu_button.collidepoint(event.pos):
                        self.back_to_menu()

                # LEVEL LÄUFT
                elif self.state == "RUNNING":

                    if self.display.abort_button.collidepoint(event.pos):
                        self.back_to_menu()

                # LEVEL GESCHAFFT
                elif self.state == "SUCCESS":

                    if self.display.restart_button.collidepoint(event.pos):
                        self.start_game()

                    elif self.display.menu_button.collidepoint(event.pos):
                        self.back_to_menu()

    # --------------------------------
    # ANZEIGE
    # --------------------------------

    def draw(self):

        if self.state == "MENU":

            self.display.draw_menu()

        elif self.current_level == self.level1:

            progress = (
                self.level1.elapsed_time / self.level1.duration
            )

            self.display.draw_level1(
                self.level1.roll,
                self.level1.pitch,
                progress,
                self.level1.elapsed_time,
                self.level1.duration,
                self.state
            )
        

        elif self.current_level == self.level2:

            self.display.draw_level2(
                self.level2,
                self.state
            )

    # --------------------------------
    # HAUPTSCHLEIFE
    # --------------------------------

    def run(self):

        self.sensor.start()

        try:

            while self.running:

                dt = self.clock.tick(60) / 1000

                self.handle_events()
                self.update_sensors(dt)
                self.update_game(dt)
                self.update_led()
                self.draw()

        finally:

            self.sensor.close()
            pygame.quit()

import pygame
import math


# Farben
BACKGROUND = (25, 25, 25)
CARD = (55, 55, 55)
PANEL = (23, 27, 37)
DARK_GREY = (55, 65, 80)
GREEN = (91, 165, 126)
GREEN_DARK = (55, 105, 77)
WHITE = (245, 245, 248)
GREY = (185, 190, 200)
RED = (190, 75, 75)


class BalanceDisplay:

    def __init__(self, screen):

        self.screen = screen
        self.width, self.height = screen.get_size()

        pygame.font.init()

        self.title_font = pygame.font.SysFont("Arial", 25, bold=True)
        self.percent_font = pygame.font.SysFont("Arial", 38, bold=True)
        self.normal_font = pygame.font.SysFont("Arial", 20)
        self.info_font = pygame.font.SysFont("Arial", 17)
        self.small_font = pygame.font.SysFont("Arial", 13)
        self.timer_font = pygame.font.SysFont("Arial", 30, bold=True)
        self.button_font = pygame.font.SysFont("Arial", 18, bold=True)
        self.logo_font = pygame.font.SysFont("Arial", 55, bold=True)

        # Buttons
        self.abort_button = pygame.Rect(370, 550, 160, 42)
        self.restart_button = pygame.Rect(230, 550, 180, 42)
        self.start_button = pygame.Rect(230, 550, 180, 42)

        # Menü-Buttons
        self.level1_button = pygame.Rect(250, 280, 400, 75)
        self.level2_button = pygame.Rect(250, 410, 400, 75)

        # Zurück zum Menü
        self.menu_button = pygame.Rect(450, 550, 220, 42)

    # --------------------------------
    # Text zeichnen
    # --------------------------------

    def draw_text(self, text, font, color, x, y):

        surface = font.render(str(text), True, color)
        rect = surface.get_rect(center=(x, y))
        self.screen.blit(surface, rect)

    # --------------------------------
    # Level-Auswahlmenü
    # --------------------------------

    def draw_menu(self):

        self.screen.fill(BACKGROUND)

        pygame.draw.rect(
            self.screen, CARD,
            (15, 15, self.width - 30, self.height - 30),
            border_radius=18
        )

        self.draw_text(
            "SMOARD", self.logo_font, WHITE,
            self.width // 2, 130
        )

        self.draw_text(
            "CHOOSE YOUR LEVEL", self.title_font, GREY,
            self.width // 2, 205
        )

        self.draw_button(
            self.level1_button, "BALANCE HOLD", GREEN_DARK
        )

        self.draw_button(
            self.level2_button, "CATCH THE TARGET", DARK_GREY
        )

        pygame.display.flip()

    # --------------------------------
    # Hauptanzeige Level 1
    # --------------------------------

    def draw_level1(self, left, right, progress, elapsed,
                    duration, state):

        self.screen.fill(BACKGROUND)

        pygame.draw.rect(
            self.screen, CARD,
            (15, 15, self.width - 30, self.height - 30),
            border_radius=18
        )

        self.draw_text(
            "LEVEL 1 - BALANCE HOLD",
            self.title_font, WHITE,
            self.width // 2, 48
        )

        pygame.draw.rect(
            self.screen, PANEL,
            (30, 115, self.width - 60, 410),
            border_radius=20
        )

        self.draw_text(
            "HALTE DAS GLEICHGEWICHT",
            self.title_font, WHITE,
            self.width // 2, 150
        )

        self.draw_side(90, 220, 180, 145, left, "LINKS")
        self.draw_side(630, 220, 180, 145, right, "RECHTS")

        self.draw_clock(
            self.width // 2, 290, 50, progress
        )

        current_second = min(int(elapsed), duration)

        self.draw_text(
            current_second, self.timer_font, GREEN,
            self.width // 2, 405
        )

        self.draw_text(
            "SEKUNDEN", self.small_font, GREY,
            self.width // 2, 430
        )

        self.draw_text(
            "Zielbereich: 45–55 %  |  Haltezeit: 10 Sekunden",
            self.info_font, GREY,
            self.width // 2, 485
        )

        if state == "WAITING":

            self.draw_button(
                self.start_button, "STARTEN", GREEN_DARK
            )

            self.draw_button(
                self.menu_button, "ZURÜCK ZUM MENÜ", DARK_GREY
            )

        elif state == "RUNNING":

            self.draw_button(
                self.abort_button, "ABBRECHEN", RED
            )

        elif state == "SUCCESS":

            self.draw_text(
                "LEVEL GESCHAFFT!",
                self.title_font, GREEN,
                self.width // 2, 185
            )

            self.draw_button(
                self.restart_button, "NEUSTART", GREEN_DARK
            )

            self.draw_button(
                self.menu_button, "ZURÜCK ZUM MENÜ", DARK_GREY
            )

        pygame.display.flip()

    # --------------------------------
    # Hauptanzeige Level 2
    # --------------------------------

    def draw_level2(self, level, state):

        self.screen.fill(BACKGROUND)

        pygame.draw.rect(
            self.screen, CARD,
            (15, 15, self.width - 30, self.height - 30),
            border_radius=18
        )

        self.draw_text(
            "LEVEL 2 - CATCH THE TARGET",
            self.title_font, WHITE,
            self.width // 2, 45
        )

        # --------------------------------
        # BOARD-KREIS
        # --------------------------------

        center_x = self.width // 2
        center_y = 285
        radius = 175

        pygame.draw.circle(
            self.screen, PANEL,
            (center_x, center_y), radius
        )

        pygame.draw.circle(
            self.screen, GREY,
            (center_x, center_y), radius, 3
        )

        # Hilfskreise
        pygame.draw.circle(
            self.screen, DARK_GREY,
            (center_x, center_y), radius // 2, 1
        )

        pygame.draw.circle(
            self.screen, DARK_GREY,
            (center_x, center_y), radius * 3 // 4, 1
        )

        # Achsen
        pygame.draw.line(
            self.screen, DARK_GREY,
            (center_x - radius, center_y),
            (center_x + radius, center_y), 1
        )

        pygame.draw.line(
            self.screen, DARK_GREY,
            (center_x, center_y - radius),
            (center_x, center_y + radius), 1
        )

        # --------------------------------
        # ZIELPOSITION
        # --------------------------------

        target_roll, target_pitch = level.get_target_position()

        scale = radius / level.max_tilt

        target_x = center_x + target_roll * scale
        target_y = center_y - target_pitch * scale

        pygame.draw.circle(
            self.screen, GREEN,
            (int(target_x), int(target_y)), 13
        )

        # --------------------------------
        # BEWEGUNGSSPUR
        # --------------------------------

        history = level.get_history()

        points = []

        for roll, pitch in history:

            x = center_x + roll * scale
            y = center_y - pitch * scale

            points.append((int(x), int(y)))

        if len(points) > 1:

            pygame.draw.lines(
                self.screen, GREY,
                False, points, 3
            )

        # --------------------------------
        # AKTUELLE POSITION
        # --------------------------------

        roll, pitch = level.get_board_position()

        current_x = center_x + roll * scale
        current_y = center_y - pitch * scale

        pygame.draw.circle(
            self.screen, WHITE,
            (int(current_x), int(current_y)), 10
        )

        pygame.draw.circle(
            self.screen, GREEN,
            (int(current_x), int(current_y)), 13, 2
        )

        # --------------------------------
        # INFORMATIONEN
        # --------------------------------

        self.draw_text(
            f"Ziele: {level.targets_caught} / {level.number_of_targets}",
            self.normal_font, WHITE,
            self.width // 2, 490
        )

        self.draw_text(
            f"Roll: {roll:.1f}°   Pitch: {pitch:.1f}°",
            self.info_font, GREY,
            self.width // 2, 520
        )

        # Haltefortschritt
        bar_x = 300
        bar_y = 545
        bar_width = 300
        bar_height = 15

        pygame.draw.rect(
            self.screen, DARK_GREY,
            (bar_x, bar_y, bar_width, bar_height),
            border_radius=7
        )

        progress = level.get_hold_progress()

        pygame.draw.rect(
            self.screen, GREEN,
            (bar_x, bar_y, int(bar_width * progress), bar_height),
            border_radius=7
        )

        # --------------------------------
        # BUTTONS
        # --------------------------------

        if state == "WAITING":

            self.draw_button(
                self.start_button, "STARTEN", GREEN_DARK
            )

            self.draw_button(
                self.menu_button, "ZURÜCK ZUM MENÜ", DARK_GREY
            )

        elif state == "RUNNING":

            self.draw_button(
                self.abort_button, "ABBRECHEN", RED
            )

        elif state == "SUCCESS":

            self.draw_text(
                "LEVEL GESCHAFFT!",
                self.title_font, GREEN,
                self.width // 2, 185
            )

            self.draw_button(
                self.restart_button, "NEUSTART", GREEN_DARK
            )

            self.draw_button(
                self.menu_button, "ZURÜCK ZUM MENÜ", DARK_GREY
            )

        pygame.display.flip()

    # --------------------------------
    # Belastungsanzeigen
    # --------------------------------

    def draw_side(self, x, y, width, height, value, label):

        pygame.draw.rect(
            self.screen, DARK_GREY,
            (x, y, width, height),
            border_radius=15
        )

        self.draw_text(
            f"{value:.0f} %",
            self.percent_font, WHITE,
            x + width // 2, y + 40
        )

        bar_y = y + 75
        bar_height = 55

        pygame.draw.rect(
            self.screen, GREEN_DARK,
            (x + 15, bar_y, width - 30, bar_height),
            border_radius=8
        )

        fill_width = int(
            (width - 30) * max(0, min(value / 100, 1))
        )

        if fill_width > 0:

            pygame.draw.rect(
                self.screen, GREEN,
                (x + 15, bar_y, fill_width, bar_height),
                border_radius=8
            )

        self.draw_text(
            label, self.normal_font, GREY,
            x + width // 2, y + height + 20
        )

    # --------------------------------
    # Runde Stoppuhr
    # --------------------------------

    def draw_clock(self, center_x, center_y, radius, progress):

        center = (center_x, center_y)

        pygame.draw.circle(
            self.screen, DARK_GREY, center, radius
        )

        pygame.draw.circle(
            self.screen, GREEN, center, radius, 4
        )

        for i in range(10):

            angle = -math.pi / 2 + i * (2 * math.pi / 10)

            x1 = center_x + math.cos(angle) * (radius - 10)
            y1 = center_y + math.sin(angle) * (radius - 10)

            x2 = center_x + math.cos(angle) * (radius - 19)
            y2 = center_y + math.sin(angle) * (radius - 19)

            pygame.draw.line(
                self.screen, WHITE,
                (x1, y1), (x2, y2), 3
            )

        angle = -math.pi / 2 + progress * 2 * math.pi

        hand_length = radius - 27

        hand_x = center_x + math.cos(angle) * hand_length
        hand_y = center_y + math.sin(angle) * hand_length

        pygame.draw.line(
            self.screen, GREEN,
            center, (hand_x, hand_y), 5
        )

        pygame.draw.circle(
            self.screen, WHITE, center, 6
        )

    # --------------------------------
    # Buttons
    # --------------------------------

    def draw_button(self, rect, text, color):

        pygame.draw.rect(
            self.screen, color, rect,
            border_radius=10
        )

        self.draw_text(
            text, self.button_font, WHITE,
            rect.centerx, rect.centery
        )

import random
import math
from collections import deque


class Level2:

    def __init__(self):

        # Einstellungen
        self.number_of_targets = 5

        # Maximale Neigung des Boards in Grad
        self.max_tilt = 8.0

        # Erlaubte Abweichung vom Ziel in Grad
        self.tolerance = 1.5

        # Wie lange das Ziel gehalten werden muss
        self.hold_duration = 1.0

        # Länge der Bewegungsspur
        self.max_history = 300

        # Spielvariablen
        self.roll = 0.0
        self.pitch = 0.0

        self.target_roll = 0.0
        self.target_pitch = 0.0

        self.targets_caught = 0
        self.hold_time = 0.0

        self.completed = False

        # Verlauf der Boardbewegung
        self.history = deque(maxlen=self.max_history)

        # Stabilitätswerte
        self.current_errors = []
        self.last_score = None
        self.best_score = None

    # ---------------------------------
    # LEVEL STARTEN
    # ---------------------------------

    def start(self):

        self.roll = 0.0
        self.pitch = 0.0

        self.targets_caught = 0
        self.hold_time = 0.0

        self.completed = False

        self.history.clear()

        self.current_errors = []
        self.last_score = None
        self.best_score = None

        self.new_target()

    # ---------------------------------
    # NEUES ZIEL ERZEUGEN
    # ---------------------------------

    def new_target(self):

        # Zufälliger Winkel zwischen 0 und 360 Grad
        angle = random.uniform(0, 2 * math.pi)

        # Ziel liegt am äußeren Kreis
        self.target_roll = (
            self.max_tilt * math.cos(angle)
        )

        self.target_pitch = (
            self.max_tilt * math.sin(angle)
        )

        self.hold_time = 0.0
        self.current_errors = []

    # ---------------------------------
    # BOARDPOSITION AKTUALISIEREN
    # ---------------------------------

    def update(self, roll, pitch, dt):

        if self.completed:
            return

        # Aktuelle IMU-Werte übernehmen
        self.roll = roll
        self.pitch = pitch

        # Position für Bewegungslinie speichern
        self.history.append((self.roll, self.pitch))

        # Abstand zwischen aktueller Position und Ziel berechnen
        error = math.sqrt(
            (self.roll - self.target_roll) ** 2
            +
            (self.pitch - self.target_pitch) ** 2
        )

        # Prüfen, ob das Ziel erreicht wurde
        if error <= self.tolerance:

            self.hold_time += dt

            # Fehlerwerte während der Haltephase speichern
            self.current_errors.append(error)

        else:

            # Haltezeit und Messung zurücksetzen
            self.hold_time = 0.0
            self.current_errors = []

        # Ziel lange genug gehalten?
        if self.hold_time >= self.hold_duration:

            self.targets_caught += 1

            # Stabilitätswert berechnen
            self.calculate_score()

            if self.targets_caught >= self.number_of_targets:

                self.completed = True

            else:

                # Neues Ziel erzeugen
                self.new_target()

    # ---------------------------------
    # STABILITÄT BERECHNEN
    # ---------------------------------

    def calculate_score(self):

        if not self.current_errors:
            return

        # Mittlere quadratische Abweichung (RMS)
        mean_squared_error = sum(
            error ** 2 for error in self.current_errors
        ) / len(self.current_errors)

        score = math.sqrt(mean_squared_error)

        self.last_score = score

        # Kleinster Wert ist der beste Wert
        if self.best_score is None or score < self.best_score:
            self.best_score = score

    # ---------------------------------
    # FORTSCHRITT
    # ---------------------------------

    def get_progress(self):

        return (
            self.targets_caught,
            self.number_of_targets
        )

    # ---------------------------------
    # HALTEFORTSCHRITT
    # ---------------------------------

    def get_hold_progress(self):

        return min(
            self.hold_time / self.hold_duration,
            1.0
        )

    # ---------------------------------
    # BOARDPOSITION FÜR DIE ANZEIGE
    # ---------------------------------

    def get_board_position(self):

        return self.roll, self.pitch

    # ---------------------------------
    # ZIELPOSITION FÜR DIE ANZEIGE
    # ---------------------------------

    def get_target_position(self):

        return self.target_roll, self.target_pitch

    # ---------------------------------
    # BEWEGUNGSLINIE FÜR DIE ANZEIGE
    # ---------------------------------

    def get_history(self):

        return list(self.history)

    # ---------------------------------
    # LEVEL ZURÜCKSETZEN
    # ---------------------------------

    def reset(self):

        self.start()

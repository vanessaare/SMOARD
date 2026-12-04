
import random


class Level2:

    def __init__(self):
        # Einstellungen
        self.number_of_targets = 5
        self.tolerance = 5
        self.hold_duration = 0.6

        # Spielvariablen
        self.target = 50
        self.targets_caught = 0
        self.hold_time = 0
        self.completed = False

    def start(self):
        """Startet das Level."""
        self.targets_caught = 0
        self.hold_time = 0
        self.completed = False

        # Erstes zufälliges Ziel erzeugen
        self.new_target()

    def new_target(self):
        """Erzeugt einen neuen zufälligen Zielwert."""
        self.target = random.randint(20, 80)
        self.hold_time = 0

    def update(self, left, right, dt):
        """
        Aktualisiert das Level.

        left: Gewichtsanteil links in Prozent
        right: Gewichtsanteil rechts in Prozent
        dt: Zeit seit dem letzten Update in Sekunden
        """

        if self.completed:
            return

        # Prüfen, ob der Spieler nahe genug am Ziel ist
        target_reached = (
            abs(left - self.target) <= self.tolerance
        )

        if target_reached:
            # Spieler muss kurz im Zielbereich bleiben
            self.hold_time += dt
        else:
            # Zeit zurücksetzen, wenn das Ziel verlassen wird
            self.hold_time = 0

        # Ziel erfolgreich getroffen?
        if self.hold_time >= self.hold_duration:

            self.targets_caught += 1

            if self.targets_caught >= self.number_of_targets:
                self.completed = True
            else:
                # Nächstes Ziel erzeugen
                self.new_target()

    def reset(self):
        """Setzt das Level zurück."""
        self.targets_caught = 0
        self.hold_time = 0
        self.completed = False
        self.target = 50

    def get_progress(self):
        """Gibt den Spielfortschritt zurück."""
        return self.targets_caught, self.number_of_targets

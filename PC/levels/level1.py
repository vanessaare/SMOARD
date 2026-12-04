
class Level1:

    def __init__(self):
        # Einstellungen
        self.target_min = 45
        self.target_max = 55
        self.duration = 10

        # Spielvariablen
        self.elapsed_time = 0
        self.completed = False

    def start(self):
        """Startet das Level."""
        self.elapsed_time = 0
        self.completed = False

    def update(self, left, right, dt):
        """
        Aktualisiert das Level.

        left: Gewichtsanteil links in Prozent
        right: Gewichtsanteil rechts in Prozent
        dt: Zeit seit dem letzten Update in Sekunden
        """

        if self.completed:
            return

        # Prüfen, ob die Gewichtsverteilung im Zielbereich liegt
        balanced = (
            self.target_min <= left <= self.target_max
        )

        if balanced:
            # Zeit wird hochgezählt
            self.elapsed_time += dt
        else:
            # Timer wird zurückgesetzt
            self.elapsed_time = 0

        # Prüfen, ob die 10 Sekunden erreicht wurden
        if self.elapsed_time >= self.duration:
            self.elapsed_time = self.duration
            self.completed = True

    def reset(self):
        """Setzt das Level zurück."""
        self.elapsed_time = 0
        self.completed = False

    def get_remaining_time(self):
        """Gibt die verbleibende Zeit zurück."""
        return max(0, self.duration - self.elapsed_time)

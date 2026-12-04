class Level1:

    def __init__(self):

        # Einstellungen
        self.tolerance = 5.0
        self.duration = 10

        # Spielvariablen
        self.elapsed_time = 0
        self.completed = False

        self.roll = 0.0
        self.pitch = 0.0

    def start(self):
        """Startet das Level."""

        self.elapsed_time = 0
        self.completed = False

    def update(self, roll, pitch, dt):
        """
        Aktualisiert das Level.

        roll: Neigung nach links/rechts
        pitch: Neigung nach vorne/hinten
        dt: Zeit seit dem letzten Update
        """

        if self.completed:
            return

        self.roll = roll
        self.pitch = pitch

        # Prüfen, ob das Board ausreichend gerade ist
        balanced = (
            abs(roll) <= self.tolerance
            and abs(pitch) <= self.tolerance
        )

        if balanced:

            self.elapsed_time += dt

        else:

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

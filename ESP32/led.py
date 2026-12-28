# RGB-Band (12 V) an der Unterseite des Boards.
# Jede Farbe wird ueber einen Transistor (z. B. IRLZ44N) geschaltet.
#
# Befehle vom Laptop (je ein Zeichen):
#   R = rot, G = gruen, B = blau, F = Farben wechseln, 0 = aus
# Ohne Verbindung pulsiert das Band blau.

from machine import Pin, PWM
from time import ticks_ms, ticks_diff

PINS = {"R": 18, "G": 19, "B": 21}

# Es leuchtet immer nur EINE Farbe mit hoechstens 30 %.
# Mehr schaffen die 3 AAA-Akkus nicht.
MAX_HELLIGKEIT = 0.30

PULS_MS = 2000      # Dauer eines Pulses
WECHSEL_MS = 500    # Dauer einer Farbe beim Farbwechsel
SCHRITT_MS = 20     # so oft wird das Band aktualisiert


class LED:

    def __init__(self, ble):

        self.ble = ble
        self.pwm = {}

        for farbe, pin in PINS.items():
            self.pwm[farbe] = PWM(Pin(pin), freq=1000, duty_u16=0)

        self.modus = "B"
        self.zustand = None
        self.start = ticks_ms()
        self.last_time = self.start

    def zeige(self, farbe, helligkeit=1.0):

        # Nur schreiben, wenn sich etwas geaendert hat
        if (farbe, helligkeit) == self.zustand:
            return

        self.zustand = (farbe, helligkeit)

        # Zuerst die anderen Farben aus, damit nie zwei gleichzeitig leuchten
        for name, pwm in self.pwm.items():
            if name != farbe:
                pwm.duty_u16(0)

        if farbe in self.pwm:
            helligkeit = min(max(helligkeit, 0.0), 1.0)
            self.pwm[farbe].duty_u16(int(65535 * MAX_HELLIGKEIT * helligkeit))

    def aus(self):

        self.zeige(None)

    def empfangen(self):

        # Alle Nachrichten abholen, die neueste gilt
        while True:

            nachricht = self.ble.lesen()

            if nachricht is None:
                return

            befehl = nachricht.strip()

            if befehl in (b"R", b"G", b"B", b"F", b"0"):
                self.modus = befehl.decode()

    def update(self):

        now = ticks_ms()

        if ticks_diff(now, self.last_time) < SCHRITT_MS:
            return

        self.last_time = now
        self.empfangen()

        zeit = ticks_diff(now, self.start)

        if not self.ble.verbunden():

            # Verbindung wird gesucht: blau pulsieren
            self.modus = "B"
            phase = (zeit % PULS_MS) / PULS_MS
            self.zeige("B", 1 - abs(2 * phase - 1))

        elif self.modus == "F":

            self.zeige("RGB"[(zeit // WECHSEL_MS) % 3])

        elif self.modus == "0":

            self.aus()

        else:

            self.zeige(self.modus)

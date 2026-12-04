# sensor_data.py - Klasse SensorData zum Einlesen von Roll- und Pitch-Werten

import time

import serial
import serial.tools.list_ports


def find_port():
    """Sucht den COM-Port des ESP32 (USB-Seriell-Chip CP210x oder CH340)."""
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        text = (p.description + " " + str(p.manufacturer)).upper()
        if "CP210" in text or "CH340" in text or "CH910" in text or "UART" in text:
            return p.device
    if len(ports) == 1:
        return ports[0].device
    raise RuntimeError("Kein ESP32 gefunden - Port angeben, z. B. SensorData('COM3')")


class SensorData:

    def __init__(self, port=None, calib_samples=20, timeout=0.5):

        self.ser = serial.Serial(port or find_port(), 115200, timeout=0)
        self.buffer = bytearray()

        self.roll = 0.0          # kalibrierter Winkel links/rechts in Grad
        self.pitch = 0.0         # kalibrierter Winkel vor/zurueck in Grad
        self.raw_roll = 0.0      # Rohwerte vom Sensor
        self.raw_pitch = 0.0

        self.roll_offset = 0.0
        self.pitch_offset = 0.0

        self.calib_samples = calib_samples   # Anzahl Messungen fuer den Nullpunkt
        self._calib_values = []
        self.calibrated = False

        self.timeout = timeout   # Sekunden ohne Daten -> Verbindung ungueltig
        self.last_data = 0.0

        self.calibrate()

    # ------------------------------------------------------------------
    def calibrate(self):
        """Nullpunkt neu bestimmen. Board ruhig und waagerecht halten!
        Die naechsten calib_samples Messungen werden gemittelt."""
        self._calib_values = []
        self.calibrated = False

    def _parse_line(self, line):
        """Eine Zeile "roll,pitch" in zwei Zahlen umwandeln, sonst None."""
        parts = line.strip().split(b",")
        if len(parts) != 2:
            return None              # z. B. Boot-Meldungen des ESP32
        try:
            roll, pitch = float(parts[0]), float(parts[1])
        except ValueError:
            return None              # kaputte Zeile
        if abs(roll) > 180 or abs(pitch) > 180:
            return None              # unmoeglicher Wert
        return roll, pitch

    def read(self):
        """Alle neuen Zeilen einlesen. Nicht blockierend - in jedem
        Schleifendurchlauf aufrufen. Gibt (roll, pitch, valid) zurueck."""

        try:
            self.buffer.extend(self.ser.read(self.ser.in_waiting))
        except serial.SerialException:
            return self.roll, self.pitch, False      # Kabel abgezogen

        while b"\n" in self.buffer:

            line, _, rest = self.buffer.partition(b"\n")
            self.buffer = bytearray(rest)

            values = self._parse_line(line)
            if values is None:
                continue

            self.raw_roll, self.raw_pitch = values
            self.last_data = time.monotonic()

            # Kalibrierung: mehrere Messungen mitteln statt nur der ersten
            if not self.calibrated:
                self._calib_values.append(values)
                if len(self._calib_values) >= self.calib_samples:
                    n = len(self._calib_values)
                    self.roll_offset = sum(v[0] for v in self._calib_values) / n
                    self.pitch_offset = sum(v[1] for v in self._calib_values) / n
                    self.calibrated = True

            self.roll = self.raw_roll - self.roll_offset
            self.pitch = self.raw_pitch - self.pitch_offset

        # Schutz, falls nie ein Zeilenende kommt
        if len(self.buffer) > 1000:
            self.buffer.clear()

        return self.roll, self.pitch, self.is_valid()

    def is_valid(self):
        """True, wenn kalibriert und in den letzten timeout Sekunden Daten kamen."""
        return self.calibrated and time.monotonic() - self.last_data < self.timeout

    def close(self):
        self.ser.close()


# ----------------------------------------------------------------------
# Test: Werte im Terminal anzeigen. Strg+C beendet.
# ----------------------------------------------------------------------
if __name__ == "__main__":
    sensor = SensorData()
    print("Verbunden mit", sensor.ser.port, "- Board ruhig halten, kalibriere ...")
    try:
        while True:
            roll, pitch, valid = sensor.read()
            if valid:
                print(f"Roll: {roll:7.2f}   Pitch: {pitch:7.2f}")
            elif not sensor.calibrated:
                print("... kalibriere")
            else:
                print("... keine Daten")
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        sensor.close()
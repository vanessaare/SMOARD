from machine import UART
import struct
from time import ticks_ms, ticks_diff


class IMU:

    def __init__(self, ble):
        self.ble = ble
        self.uart = UART(2, baudrate=9600,
                         tx=17, rx=16, timeout=0)

        self.buffer = bytearray()
        self.last_time = ticks_ms()
        self.interval = 10

    def read(self):

        if self.uart.any():
            self.buffer.extend(self.uart.read() or b"")

        angles = None

        while len(self.buffer) >= 11:

            # Paketanfang suchen
            if self.buffer[0] != 0x55:
                del self.buffer[0]
                continue

            packet = self.buffer[:11]

            # Prüfsumme kontrollieren
            if sum(packet[:10]) % 256 != packet[10]:
                del self.buffer[0]
                continue

            del self.buffer[:11]

            # Winkelpaket auswerten
            if packet[1] == 0x53:

                x, y = struct.unpack("<hh", packet[2:6])

                roll = x * 180 / 32768
                pitch = y * 180 / 32768

                angles = roll, pitch

        return angles

    def update(self):

        now = ticks_ms()

        if ticks_diff(now, self.last_time) >= self.interval:

            self.last_time = now
            angles = self.read()

            if angles is not None:
                self.send(angles)

    def send(self, angles):

        if self.ble.verbunden():

            roll, pitch = angles
            self.ble.senden(f"{roll:.2f},{pitch:.2f}\n")
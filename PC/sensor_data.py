import serial
import time


class SensorData:

    def __init__(self, port="COM3"):

        self.ser = serial.Serial(port, 115200, timeout=0)
        self.buffer = bytearray()

        self.roll = 0
        self.pitch = 0

        self.roll_offset = None
        self.pitch_offset = None
        self.last_data = 0

    def read(self):

        self.buffer.extend(self.ser.read(self.ser.in_waiting))

        while b"\n" in self.buffer:

            line, _, self.buffer = self.buffer.partition(b"\n")

            try:
                roll, pitch = map(float, line.split(b","))
            except ValueError:
                continue

            # Erste gültige Messung als Nullpunkt
            if self.roll_offset is None:
                self.roll_offset = roll
                self.pitch_offset = pitch

            self.roll = roll - self.roll_offset
            self.pitch = pitch - self.pitch_offset
            self.last_data = time.monotonic()

        valid = time.monotonic() - self.last_data < 0.5

        return self.roll, self.pitch, valid
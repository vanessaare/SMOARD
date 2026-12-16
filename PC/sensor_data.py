import time
from bleak import BleakClient, BleakScanner


TX_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"


class SensorData:

    def __init__(self):

        self.client = None
        self.buffer = bytearray()

        self.roll = 0.0
        self.pitch = 0.0

        self.roll_offset = 0.0
        self.pitch_offset = 0.0

        self.calib_samples = 20
        self.calib_values = []
        self.calibrated = False

        self.last_data = 0.0
        self.timeout = 0.5

    async def connect(self):

        device = await BleakScanner.find_device_by_name("SMOARD")

        if device is None:
            raise RuntimeError("SMOARD nicht gefunden")

        self.client = BleakClient(device)

        await self.client.connect()
        await self.client.start_notify(TX_UUID, self.receive)

        print("SMOARD verbunden")

    def receive(self, sender, data):

        self.buffer.extend(data)

        while b"\n" in self.buffer:

            line, _, self.buffer = self.buffer.partition(b"\n")

            try:
                roll, pitch = map(float, line.split(b","))
            except ValueError:
                continue

            if not (-180 <= roll <= 180 and -180 <= pitch <= 180):
                continue

            self.process(roll, pitch)

    def process(self, roll, pitch):

        self.last_data = time.monotonic()

        if not self.calibrated:

            self.calib_values.append((roll, pitch))

            if len(self.calib_values) >= self.calib_samples:

                n = len(self.calib_values)

                self.roll_offset = sum(
                    v[0] for v in self.calib_values
                ) / n

                self.pitch_offset = sum(
                    v[1] for v in self.calib_values
                ) / n

                self.calibrated = True

        self.roll = roll - self.roll_offset
        self.pitch = pitch - self.pitch_offset

    def read(self):

        valid = (
            self.client is not None
            and self.client.is_connected
            and self.calibrated
            and time.monotonic() - self.last_data < self.timeout
        )

        return self.roll, self.pitch, valid

    async def close(self):

        if self.client is not None:
            await self.client.disconnect()
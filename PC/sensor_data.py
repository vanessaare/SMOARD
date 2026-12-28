import time
import asyncio
import threading
from bleak import BleakClient, BleakScanner


TX_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"  # Board -> Laptop
RX_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"  # Laptop -> Board


class SensorData:

    def __init__(self):

        self.roll = 0.0
        self.pitch = 0.0

        self.roll_offset = 0.0
        self.pitch_offset = 0.0

        self.calib_values = []
        self.calib_samples = 20
        self.calibrated = False

        self.last_data = 0.0
        self.timeout = 0.5

        self.connected = False
        self.running = False
        self.buffer = bytearray()

        # Gewünschte Farbe des LED-Bands
        self.led = "B"

        self.lock = threading.Lock()

    def start(self):

        self.running = True

        self.thread = threading.Thread(
            target=self.ble_thread,
            daemon=True
        )

        self.thread.start()

    def ble_thread(self):

        asyncio.run(self.connect())

    async def connect(self):

        try:

            print("Suche SMOARD ...")

            device = await BleakScanner.find_device_by_name(
                "SMOARD", timeout=10.0
            )

            if device is None:
                print("SMOARD nicht gefunden")
                return

            async with BleakClient(device) as client:

                await client.start_notify(TX_UUID, self.receive)

                self.connected = True

                print("SMOARD verbunden!")
                print("Board waagerecht halten – Kalibrierung")

                led_sent = None

                while self.running and client.is_connected:

                    led_sent = await self.send_led(client, led_sent)

                    await asyncio.sleep(0.05)

        except Exception as error:

            print("Bluetooth-Fehler:", error)

        finally:

            self.connected = False

    async def send_led(self, client, led_sent):
        """Schickt die LED-Farbe ans Board, aber nur wenn sie sich ändert."""

        led = self.led

        if led == led_sent:
            return led_sent

        try:

            await client.write_gatt_char(
                RX_UUID, led.encode(), response=False
            )

        except Exception as error:

            # Das Spiel soll auch ohne LED-Band weiterlaufen
            print("LED-Fehler:", error)

        return led

    def set_led(self, command):
        """R = rot, G = grün, B = blau, F = Farbwechsel, 0 = aus"""

        self.led = command

    def receive(self, sender, data):
        print("BLE empfangen:", data)
        self.buffer.extend(data)

        while b"\n" in self.buffer:

            line, _, self.buffer = self.buffer.partition(b"\n")

            try:
                roll, pitch = map(float, line.split(b","))
            except ValueError:
                continue

            if -180 <= roll <= 180 and -180 <= pitch <= 180:

                self.process(roll, pitch)

    def process(self, roll, pitch):

        with self.lock:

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

                    print("Kalibrierung abgeschlossen")

            self.roll = roll - self.roll_offset
            self.pitch = pitch - self.pitch_offset

    def read(self):

        with self.lock:

            valid = (
                self.connected
                and self.calibrated
                and time.monotonic() - self.last_data < self.timeout
            )

            return self.roll, self.pitch, valid

    def close(self):

        self.running = False
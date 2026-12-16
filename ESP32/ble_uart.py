# =============================================================================
# HWSE WS 2026/27 - Assignment 2
# ble_uart.py - BLE-"UART" (Nordic UART Service) fuer den ESP32
#
# Dieses Modul ist FERTIG und darf unveraendert verwendet werden.
# Es macht den ESP32 zu einem BLE-Geraet, mit dem sich Smartphone-Apps wie
#   - "Serial Bluetooth Terminal" (Android)
#   - "Bluefruit Connect" (Android + iOS, Modus "UART" bzw. "Controller")
#   - "nRF Connect" / "nRF Toolbox" (Android + iOS)
# verbinden koennen, um Text hin und her zu schicken.
#
# Verwendung:
#   from ble_uart import BLEUART
#   ble = BLEUART("HWSE-Team01")
#   ble.on_rx(meine_funktion)      # optional: wird bei jeder Nachricht aufgerufen
#   nachricht = ble.lesen()        # bytes oder None
#   ble.senden("Hallo Handy\n")    # str oder bytes
#   ble.verbunden()                # True / False
#
# Hinweis: on_rx-Callbacks werden vom BLE-Stack ausgeloest - behandelt sie
# wie eine ISR: nur Flag setzen, Arbeit in der Hauptschleife!
# =============================================================================

import bluetooth
import struct
from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)

_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)

# Nordic UART Service (NUS) - Standard-UUIDs, die die Apps kennen
_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_READ | _FLAG_NOTIFY)
_UART_RX = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE)
_UART_SERVICE = (_UART_UUID, (_UART_TX, _UART_RX))

_ADV_TYPE_FLAGS = const(0x01)
_ADV_TYPE_NAME = const(0x09)
_ADV_TYPE_UUID128_COMPLETE = const(0x07)

_MAX_NACHRICHTEN = const(10)   # so viele Nachrichten werden maximal zwischengespeichert
_NOTIFY_CHUNK = const(20)      # Standard-BLE-Paket: max. 20 Byte Nutzdaten


def _adv_feld(typ, wert):
    return struct.pack("BB", len(wert) + 1, typ) + wert


class BLEUART:
    def __init__(self, name="HWSE-ESP32", rx_puffer=100):
        self._name = name
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._tx_handle, self._rx_handle),) = self._ble.gatts_register_services((_UART_SERVICE,))
        self._ble.gatts_set_buffer(self._rx_handle, rx_puffer, True)
        self._verbindungen = set()
        self._nachrichten = []
        self._callback = None
        # Advertising: Name im Advertising-Paket, Service-UUID in der Scan-Antwort
        self._adv_data = _adv_feld(_ADV_TYPE_FLAGS, struct.pack("B", 0x06)) + _adv_feld(_ADV_TYPE_NAME, name.encode())
        self._resp_data = _adv_feld(_ADV_TYPE_UUID128_COMPLETE, bytes(_UART_UUID))
        self._advertise()

    # ---------- intern ----------
    def _advertise(self, intervall_us=500000):
        self._ble.gap_advertise(intervall_us, adv_data=self._adv_data, resp_data=self._resp_data)

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            self._verbindungen.add(conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            self._verbindungen.discard(conn_handle)
            self._advertise()                 # wieder sichtbar werden
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            if conn_handle in self._verbindungen and value_handle == self._rx_handle:
                if len(self._nachrichten) < _MAX_NACHRICHTEN:
                    self._nachrichten.append(self._ble.gatts_read(self._rx_handle))
                if self._callback:
                    self._callback()

    # ---------- oeffentlich ----------
    def on_rx(self, callback):
        """callback() wird nach jeder empfangenen Nachricht aufgerufen (wie eine ISR behandeln)."""
        self._callback = callback

    def verbunden(self):
        return len(self._verbindungen) > 0

    def lesen(self):
        """Aelteste empfangene Nachricht (bytes) oder None. Eine App-Sendung = eine Nachricht."""
        if self._nachrichten:
            return self._nachrichten.pop(0)
        return None

    def senden(self, daten):
        """Text (str) oder bytes an alle verbundenen Geraete schicken (wird in 20-Byte-Pakete zerlegt)."""
        if isinstance(daten, str):
            daten = daten.encode()
        for conn in self._verbindungen:
            for i in range(0, len(daten), _NOTIFY_CHUNK):
                self._ble.gatts_notify(conn, self._tx_handle, daten[i:i + _NOTIFY_CHUNK])

    def trennen(self):
        for conn in self._verbindungen:
            self._ble.gap_disconnect(conn)
        self._verbindungen.clear()

from imu import IMU
from ble_uart import BLEUART
from led import LED


def main():

    ble = BLEUART("SMOARD")
    imu = IMU(ble)
    led = LED(ble)

    try:

        while True:
            imu.update()
            led.update()

    finally:

        # Band ausschalten, wenn das Programm beendet wird
        led.aus()


if __name__ == "__main__":       # guard to ensure main() is only called when the script is run directly
    main()
    
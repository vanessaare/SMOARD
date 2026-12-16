from imu import IMU
from ble_uart import BLEUART


def main():

    ble = BLEUART("SMOARD")
    imu = IMU(ble)

    while True:
        imu.update()
        

if __name__ == "__main__":       # guard to ensure main() is only called when the script is run directly
    main()
    
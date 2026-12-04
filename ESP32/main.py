from imu import IMU

imu = IMU()

while True:
    imu.update()

if __name__ == "__main__":       # guard to ensure main() is only called when the script is run directly
    main()
    
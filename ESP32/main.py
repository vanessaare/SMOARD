from imu import IMU

imu = IMU()

while True:
    imu.update()

if __name__ == "__main__":
    main()
    
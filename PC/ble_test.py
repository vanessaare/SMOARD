import asyncio
from bleak import BleakScanner


async def main():

    print("Suche Bluetooth-Geräte ...")

    devices = await BleakScanner.discover(timeout=5.0)

    for device in devices:
        print(device.name, device.address)


if __name__ == "__main__":
    asyncio.run(main())
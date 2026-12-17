"""Dump GATT services/characteristics for Gelius watch."""
import asyncio
from bleak import BleakScanner, BleakClient

ADDRESS = "F3:09:05:07:F2:AD"


async def main():
    print(f"Scanning for {ADDRESS}...")
    device = await BleakScanner.find_device_by_address(ADDRESS, timeout=15.0)
    if not device:
        print("DEVICE NOT FOUND")
        return
    print(f"Found: {device.name} {device.address}")

    async with BleakClient(device) as client:
        print(f"Connected: {client.is_connected}")
        svcs = client.services
        for svc in svcs:
            print(f"Service: {svc.uuid}")
            for ch in svc.characteristics:
                props = ",".join(ch.properties)
                print(f"  Char: {ch.uuid} handle={ch.handle} props=[{props}]")
                for d in ch.descriptors:
                    print(f"    Desc: {d.uuid} handle={d.handle}")

        # Try to read CCCD at 0x0013
        try:
            val = await client.read_gatt_char(0x0013)
            print(f"\nCCCD 0x0013 current value: {val.hex(' ')}")
        except Exception as e:
            print(f"\nCCCD 0x0013 read failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())

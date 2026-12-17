"""BLE connect + GATT discovery test for Gelius watch."""
import asyncio
import sys
from bleak import BleakScanner, BleakClient

ADDRESS = "F3:09:05:07:F2:AD"


async def main():
    print(f"Scanning for {ADDRESS}...")
    device = await BleakScanner.find_device_by_address(ADDRESS, timeout=10.0)
    if not device:
        print("DEVICE NOT FOUND. Make sure watch is awake and near PC, iPhone BT is off.")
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

        # Try reading MTU-ish info via CCCD on 0x0013 if present
        for ch in svcs.characteristics:
            if ch.handle == 0x0012:
                print(f"\nFound sifli_sd char at handle {ch.handle}, props={ch.properties}")
            if ch.handle == 0x0013:
                print(f"Found CCCD at handle {ch.handle}")


if __name__ == "__main__":
    asyncio.run(main())

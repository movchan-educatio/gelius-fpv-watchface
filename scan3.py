import asyncio, time
from bleak import BleakScanner

seen = {}

def cb(dev, adv):
    name = (adv.local_name or dev.name or "").strip()
    key = dev.address
    rssi = adv.rssi
    info = (name, rssi, [u[:8] for u in (adv.service_uuids or [])], {hex(k): v.hex() for k, v in (adv.manufacturer_data or {}).items()})
    old = seen.get(key)
    seen[key] = info
    if old is None or (name and not old[0]):
        print(f"[{time.strftime('%H:%M:%S')}] {key} {info}", flush=True)

async def main():
    print("Live scan 25s (printing new/renamed devices)...", flush=True)
    async with BleakScanner(detection_callback=cb):
        await asyncio.sleep(25)
    print(f"\nTotal {len(seen)} unique devices:")
    for k, v in sorted(seen.items(), key=lambda kv: kv[1][1], reverse=True):
        print(f"  {v[1]:>4} dBm {k} {v[0]!r} svc={v[2]} mfr={v[3]}")

asyncio.run(main())

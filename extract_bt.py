import os, tarfile
arc = r"C:\Users\USER_UA\Desktop\gelius-watchface\sysdiagnose_2026_12_16_19_57_19+0200_iPhone_OS_iPhone_24A446_tar.gz"
out = r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture"
os.makedirs(out, exist_ok=True)
picked = 0
with tarfile.open(arc, "r:gz") as t:
    for m in t:
        n = m.name
        wanted = False
        if m.isfile():
            if "/logs/Bluetooth/" in n and (n.endswith(".pklg") or n.endswith(".txt") or n.endswith(".plist")):
                wanted = True
            if n.endswith("/logs/Bluetooth/bluetoothd-hci-latest.pklg"):
                wanted = True
        if wanted:
            print(f"{m.size:>12} {n}", flush=True)
            t.extract(m, out, filter="data")
            picked += 1
print("picked", picked)

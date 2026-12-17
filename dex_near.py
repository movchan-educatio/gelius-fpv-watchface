import zipfile, re, sys
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile("apk_analysis/dafit.apk")
dex=z.read("classes.dex")
strs=[m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{2,}", dex)]
keys=["https://api.moyoung.com/sifli/faces", "wf_lzo.bin", "wf.bin", "CRPSifliSupportWatchFaceInfo", "SifliWatchFaceStoreEntity", "SifliWatchFaceEntity", "broadcastName", "BroadcastName", "BROADCAST_NAME", "sifli/faces", "getTpls", "tpls"]
for k in keys:
    idx=[i for i,s in enumerate(strs) if k in s]
    print("####", k, len(idx))
    for i in idx[:4]:
        print("  ...", strs[max(0,i-6):i+7])

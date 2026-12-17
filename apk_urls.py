import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for dn in ("classes.dex","classes2.dex"):
    dex=z.read(dn)
    strs=sorted(set(m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{4,}", dex)))
    print("====",dn)
    pats=re.compile(r"https?://|moyoung|/sifli|\.zip|\.bin\b|preview_url|broadcast_name|tpls|watch_face_id", re.I)
    for s in strs:
        if pats.search(s) and len(s)<220: print(s)

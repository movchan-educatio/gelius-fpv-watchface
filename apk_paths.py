import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for dn in ("classes.dex","classes2.dex"):
    dex=z.read(dn)
    strs=sorted(set(m.group().decode('latin1') for m in re.finditer(rb"[\x20-\x7e]{3,}", dex)))
    print("====",dn)
    for s in strs:
        if (("/" in s and re.search(r"\.(bin|zip|png|jpg|gif|json|dat|cfg|txt|svg|webp|ez|ep)$", s, re.I)) or re.search(r"images?_fs|watchface/|watch_face/|dynamic_bg|moy_", s, re.I)) and len(s)<200:
            print(repr(s))

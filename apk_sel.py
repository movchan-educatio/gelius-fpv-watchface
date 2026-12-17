import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for dn in ("classes.dex","classes2.dex"):
    dex=z.read(dn)
    strs=sorted(set(m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{4,}", dex)))
    print("====",dn,len(strs))
    pats=re.compile(r"sifli|ezip|watch.?face|watchface", re.I)
    sel=[s for s in strs if pats.search(s) and len(s)<180]
    for s in sel: print(s)

import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for dn in ("classes.dex","classes2.dex"):
    dex=z.read(dn)
    strs=[m.group().decode('latin1') for m in re.finditer(rb"[\x20-\x7e]{4,}", dex)]
    print("====",dn,len(strs))
    kw=re.compile(r"sifli|ezip|lzo|images_fs|/data/|/mnt/|/sdcard|\.bin\b|\.zip\b|dynamic|watch.?face.*(file|path|url|bg|background)|\.(png|jpg|gif)\b|download.*face|face.*download", re.I)
    seen=set(); c=0
    for s in strs:
        if kw.search(s) and s not in seen:
            seen.add(s); c+=1
            if len(s)<160: print(repr(s))
    print("matches",c)

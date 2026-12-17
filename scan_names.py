import zipfile, re
z=zipfile.ZipFile(r"apk_analysis\dafit.apk")
pats=["sifli","images_fs","user_bg","dynamic_bg","0012","moy_user","sifli_sd","SIFLI","Sifli","ezip","EZIP","watchface","face.bin","config.txt"]
for name in z.namelist():
    if not (name.endswith(".dex") or name.startswith("assets/") or name.endswith(".xml") or name.endswith(".json") or name.startswith("res/raw")): continue
    try: data=z.read(name)
    except: continue
    hits=[]
    for p in pats:
        c=data.count(p.encode("utf-8"))+data.count(p.encode("utf-16le"))
        if c: hits.append(f"{p}:{c}")
    if hits: print(name, len(data), " ".join(hits))

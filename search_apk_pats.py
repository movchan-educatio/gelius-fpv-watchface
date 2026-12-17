import zipfile, re
z=zipfile.ZipFile(r"apk_analysis\dafit.apk")
for name in z.namelist():
    if name.endswith(".dex") or name.endswith(".so") or name.startswith("assets/"):
        data=z.read(name)
        hits=[]
        for pat in [b"sifli_sd", b"images_fs", b"moy_user_bg", b"dynamic_bg", b"png2Ezip", b"EZIP", b"ezip", b"wf_lzo", b"wf.bin"]:
            idx=data.find(pat)
            if idx>=0: hits.append((pat.decode(), idx))
        if hits: print(name, len(data), hits[:12])

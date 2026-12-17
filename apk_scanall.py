import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
pats=[b"wf_lzo", b"wf.bin", b"moy_user_bg", b"images_fs", b"dynamic_bg", b"ezip", b"sifli", b"watch_face", b"watchface", b"outimg", b"tpls"]
for n in z.namelist():
    if n.endswith("/"): continue
    try: d=z.read(n)
    except: continue
    for p in pats:
        if p.lower() in d.lower():
            print(n, p.decode(), d.lower().count(p.lower()))

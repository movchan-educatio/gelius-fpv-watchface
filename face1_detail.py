import zipfile, re, sys, os, struct
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile("faces_api/face1.zip")
for n in z.namelist():
    d=z.read(n)
    print("=====", n, len(d), d[:64].hex(" "))
    if n.endswith(".dsc"):
        print(d.decode("utf-8","replace"))
    if n.endswith(".so"):
        ss=[m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{4,}", d)]
        interesting=[s for s in ss if re.search(r"ezip|lv_|wf|watch|res|png|jpg|dsc|images_fs|dynamic|error|version|resource|main", s, re.I)]
        print("strings", len(ss), "interesting", len(interesting))
        for s in interesting[:80]: print("  ", s[:160])

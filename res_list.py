import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for n in z.namelist():
    if n.startswith("res/") and not re.search(r"\.(png|jpg|webp|xml|9\.png)$", n):
        try:
            d=z.read(n)
            if len(d)>100 and (n.endswith(".json") or n.endswith(".dat") or n.endswith(".txt")):
                print(z.getinfo(n).file_size, n, d[:80])
        except: pass

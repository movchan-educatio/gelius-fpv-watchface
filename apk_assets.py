import zipfile
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for n in z.namelist():
    if n.startswith("lib/") or n.startswith("assets/"):
        print(z.getinfo(n).file_size, n)

import zipfile
z=zipfile.ZipFile("apk_analysis/dafit.apk")
d=z.read("res/bI.json")
print(len(d)); print(d[:3000].decode("utf-8","replace"))

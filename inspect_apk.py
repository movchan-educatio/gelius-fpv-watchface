import zipfile, re, sys
z=zipfile.ZipFile("apk_analysis/dafit.apk")
names=z.namelist()
print("entries",len(names))
for n in names[:40]: print(n, z.getinfo(n).file_size)
print("...")
# largest entries
for n in sorted(names,key=lambda n:-z.getinfo(n).file_size)[:25]:
    print(z.getinfo(n).file_size, n)
# find strings across all files (esp dex, assets)
pats=[b"moy_user_bg", b"dynamic_bg", b"images_fs", b"sifli_sd", b"watchface", b"watch_face", b"eZIP", b"ezip"]
for p in pats:
    hits=[]
    for n in names:
        if n.endswith(('.apk','.so','.png','.jpg','.webp','.ogg','.mp3','.ttf','.otf')): continue
        try:
            d=z.read(n)
            if p in d: hits.append((n,d.count(p)))
        except Exception as e: pass
    print(p, hits[:15])

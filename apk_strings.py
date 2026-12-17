import zipfile, re, collections
z=zipfile.ZipFile("apk_analysis/dafit.apk")
dex=z.read("classes.dex")
strs=[m.group().decode('latin1') for m in re.finditer(rb"[\x20-\x7e]{5,}", dex)]
print("dex strings", len(strs))
kw=re.compile(r"watch.?face|images_fs|dynamic|\.bin|ezip|lzo|sifli|moy_?user|gallery|dial|custom.*face|face.*(gif|anim|video)|anim.*face", re.I)
seen=set()
for s in strs:
    if kw.search(s) and s not in seen:
        seen.add(s)
        if any(k in s.lower() for k in ("watch_face","watchface","face","image","ezip","sifli","dynamic")) and len(s)<120:
            print(repr(s))

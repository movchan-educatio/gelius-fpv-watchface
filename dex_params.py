import zipfile, re, sys
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile("apk_analysis/dafit.apk")
dex=z.read("classes.dex")
strs=sorted(set(m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{3,}", dex)))
for pat in [r"^broadcast", r"broadcast.*name", r"^device.*(type|model|name)", r"^sn$|^mac$|^id$", r"tpls", r"^tpl", r"faces?", r"^watch_?face.*(url|id|name|type|preview)", r"^preview", r"watch_face_id"]:
    hits=[s for s in strs if re.search(pat, s, re.I) and len(s)<100]
    print("###",pat,len(hits)); print(hits[:60])

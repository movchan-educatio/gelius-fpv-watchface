import zipfile, re, sys
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile("apk_analysis/dafit.apk")
dex=z.read("classes.dex")
strs=sorted(set(m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{3,}", dex)))
sel=[s for s in strs if "sifli" in s.lower() and len(s)<160]
for s in sel: print(s)

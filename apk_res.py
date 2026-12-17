import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
cfg=z.read("assets/config.txt")
print("config head:", cfg[:400])
ss=[m.group().decode('latin1') for m in re.finditer(rb"[\x20-\x7e]{4,}", cfg)]
print("cfg strings", len(ss), ss[:30])
res=z.read("resources.arsc")
rs=sorted(set(m.group().decode("utf-16le", "ignore") for m in re.finditer(rb"(?:[\x20-\x7e]\x00){4,}", res)))
print("utf16 res strings", len(rs))
kw=re.compile(r"watch.?face|sifli|ezip|dynamic|custom|gallery|photo|album|dial|animat", re.I)
sel=[s for s in rs if kw.search(s) and len(s)<150]
for s in sel[:120]: print(repr(s))

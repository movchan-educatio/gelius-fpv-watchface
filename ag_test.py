import zipfile, sys
from androguard.core.dex import DEX
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile("apk_analysis/dafit.apk")
d=DEX(z.read("classes.dex"))
print("classes", len(d.get_classes()), "methods", len(d.get_methods()), "strings", len(d.get_strings()))
c=d.get_classes()[0]
print(type(c), [x for x in dir(c) if "method" in x.lower() or "string" in x.lower() or "name" in x.lower()][:30])
m=d.get_methods()[0]
print(type(m), [x for x in dir(m) if "instr" in x.lower() or "source" in x.lower() or "name" in x.lower() or "descr" in x.lower()][:30])
try:
    ins=list(m.get_instructions())
    print("nins", len(ins), type(ins[0]) if ins else None)
    if ins: print([x for x in dir(ins[0]) if not x.startswith("_")][:40])
except Exception as e: print("instr err", e)
# check get_strings types
s=d.get_strings()[0]; print(type(s), s if isinstance(s,(str,bytes)) else dir(s)[:20])

import zipfile, sys, re
from loguru import logger
logger.remove()
from androguard.core.dex import DEX
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for dn in ("classes.dex","classes2.dex"):
    d=DEX(z.read(dn))
    pat=re.compile(r"(sifli|watchface|watch_face|ezip)", re.I)
    cls=sorted(set(c.get_name() for c in d.get_classes() if pat.search(c.get_name())))
    print("====",dn,len(cls))
    for n in cls: print(n)

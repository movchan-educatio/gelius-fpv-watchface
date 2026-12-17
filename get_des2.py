from loguru import logger
logger.remove()
from androguard.core.apk import APK
from androguard.core.axml import ARSCParser
import zipfile
z=zipfile.ZipFile('apk_analysis/dafit.apk')
arsc=ARSCParser(z.read('resources.arsc'))
# get string pool and packages
pkgs=arsc.get_packages_names()
print('pkgs',pkgs)
# inspect resources for id 0x7f... not straightforward; use get_strings
for pkg in pkgs:
    for loc in ['', 'en', 'en-rUS', 'uk', 'uk-rUA', 'ru', 'ru-rRU', 'zh-rCN']:
        try:
            vals=arsc.get_strings(pkg, loc)
            hits={k:v for k,v in vals.items() if isinstance(v,str) and any(x in v.lower() for x in ['des_key','des_iv'])}
            if hits: print(pkg,loc,hits)
        except Exception as e: pass
# Dump all strings containing likely DES 24-byte around des_ names from raw arsc
import re
d=z.read('resources.arsc')
# parse string pool manually? find utf8 strings
ss=[m.group().decode('utf-8','replace') for m in re.finditer(rb'[\x20-\x7e]{6,}', d)]
for i,s in enumerate(ss):
    if s in ('des_key','des_iv'):
        print('found str index',i,s)
        for t in ss[i-3:i+5]: print('   ',repr(t))

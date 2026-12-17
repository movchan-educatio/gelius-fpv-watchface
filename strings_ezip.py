import re
d=open('apk_analysis/libezip.so','rb').read()
print('size',len(d))
ss=[(m.start(),m.group().decode('latin1')) for m in re.finditer(rb'[\x20-\x7e]{4,}', d)]
for off,s in ss:
    if re.search(r'anim|frame|ezip|png|rgb|compress|encode|decode|argb|565|option|repeat|delay|lib', s, re.I):
        print(hex(off),repr(s[:160]))

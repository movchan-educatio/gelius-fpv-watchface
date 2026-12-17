import re
t=open(r"dafit_src/sources/d4/a.java",encoding="utf-8").read().splitlines()
# search for format strings/patterns like 0x0200 0x6473, or write methods, or method calls in O() other than listed
for i,l in enumerate(t,1):
    if '6473' in l or '0200' in l or '0x0010' in l or '0x0012' in l or 'sifli' in l.lower():
        print(i, l)

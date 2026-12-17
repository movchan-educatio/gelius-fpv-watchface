import re
p='dafit_src/sources/n3/a.java'
lines=open(p,encoding='utf-8').read().splitlines()
for i,l in enumerate(lines,1):
    if re.search(r'WatchFace|watchFace', l) and not l.strip().startswith('//'):
        print(i, l.strip()[:200])

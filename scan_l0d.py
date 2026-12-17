import re
p='dafit_src/sources/l0/d.java'
lines=open(p,encoding='utf-8').read().splitlines()
for i,l in enumerate(lines,1):
    if re.search(r'public .* (U|S|U0|L0|p1|r|M0|N0|sendDisplayWatchFace|deleteWatchFace|queryWatchFace|b\()\(', l) or re.search(r'WatchFace|watchFace|Sifli|SupportWatchFace|catchWatchFace|f343|o0\.b\(', l):
        print(i, l.strip()[:190])

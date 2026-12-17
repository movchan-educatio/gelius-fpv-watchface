import re
p='dafit_src/sources/d4/a.java'
lines=open(p,encoding='utf-8').read().splitlines()
for i,l in enumerate(lines,1):
    if re.search(r'public .* (r0|c0|G0|v0|w0|U|querySupport|sendDisplayWatchFace|deleteWatchFace|queryDisplayWatchFace|M0)\(', l):
        print('###',i,l.strip())
        for j in range(i, min(len(lines), i+30)):
            print(j+1, lines[j])

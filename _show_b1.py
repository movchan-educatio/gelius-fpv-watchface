import os,re
p='dafit_src/sources/l1/b1.java'
lines=open(p,encoding='utf-8',errors='ignore').read().splitlines()
for i,l in enumerate(lines,1):
    if 440<=i<=560 or 'sendWatchFaceBackground' in l or 'onTransCompleted' in l or 'onTransFile' in l or 'a()' in l or 'L0(' in l:
        print(f'{i}: {l}')

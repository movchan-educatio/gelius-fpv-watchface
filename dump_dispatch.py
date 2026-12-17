import re
p='dafit_src/sources/d4/a.java'
lines=open(p,encoding='utf-8').read().splitlines()
for i,l in enumerate(lines,1):
    if re.search(r'= -124|= -76|= -73|-124|\bV1\(|\bX1\(|\bW1\(', l):
        print('###',i,l.strip())
        for j in range(max(0,i-3), min(len(lines), i+45)):
            print(j+1, lines[j])

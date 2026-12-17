import re
lines=open('dafit_src/sources/d4/a.java',encoding='utf-8').read().splitlines()
for i,l in enumerate(lines,1):
    if re.search(r'void j2\(', l):
        for j in range(i-1, min(len(lines), i+70)):
            print(j+1, lines[j])
        break

import re
t=open(r"dafit_src/sources/d4/a.java",encoding="utf-8").read().splitlines()
for i,l in enumerate(t,1):
    if re.search(r'^\s*(public|private|protected|static).*\bt\(byte\[\]', l) or re.search(r'boolean t\(', l):
        print("found", i)
        for j in range(i-1, min(len(t), i+160)):
            print(j+1, t[j])
        break

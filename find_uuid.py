import os,re
root="dafit_src/sources"
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if re.search(r'getUuid\(\)|getCharacteristics\(\)|getServices\(\)|getService\(', t):
            print(p.replace('\\','/'), len(t))

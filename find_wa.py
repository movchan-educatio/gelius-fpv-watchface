import os,re
root="dafit_src/sources"
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        try: t=open(p,encoding='utf-8',errors='ignore').read()
        except: continue
        if re.search(r'implements\s+w\.a\b', t) or 'CRPBleConnection b(' in t:
            print(p.replace('\\','/'))

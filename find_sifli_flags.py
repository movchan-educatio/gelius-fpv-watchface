import os,re
root='dafit_src/sources'
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if re.search(r'\bboolean F\(\)|\bint h\(\)|mcuPlatform|isSifli', t):
            hits=[(i+1,l.strip()[:180]) for i,l in enumerate(t.splitlines()) if re.search(r'\bboolean F\(\)|\bint h\(\)|mcuPlatform|isSifli|"SFL"', l)]
            if hits:
                print('###',p.replace('\\','/'))
                for i,l in hits[:12]: print('  ',i,l)

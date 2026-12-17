import os,re
root='dafit_src/sources'
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if 'config.txt' in t:
            print('###',p.replace('\\','/'))
            for i,l in enumerate(t.splitlines(),1):
                if 'config' in l.lower() and ('txt' in l.lower() or 'asset' in l.lower() or 'BandConfig' in l or 'decrypt' in l.lower()):
                    print(i,l.strip()[:200])

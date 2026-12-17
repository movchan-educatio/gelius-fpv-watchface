import os,re
root='dafit_src/sources'
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if 'LocalBandConfigReader' in t or ('BandConfigEntity' in t and 'decrypt' in t.lower()):
            print(p.replace('\\','/'))
            if 'LocalBandConfigReader' in t and 'p0' not in p:
                for i,l in enumerate(t.splitlines(),1):
                    if re.search(r'LocalBandConfigReader|BandConfigEntity|decrypt|AES|Base64|getBandConfig|saveBandConfig', l, re.I): print(' ',i,l.strip()[:180])

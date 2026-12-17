import os,re
root='dafit_src/sources'
pats=['mcuPlatform','isSifli','setMcuPlatform','compressionTypeValueOf','SIFLI','hasWatchFaceStore','getFaceNumber','setFaceNumber']
for pat in pats:
    print('\n=====',pat)
    cnt=0
    for dp,dn,fn in os.walk(root):
        for f in fn:
            if not f.endswith('.java'): continue
            p=os.path.join(dp,f)
            t=open(p,encoding='utf-8',errors='ignore')
            hit=False
            for i,l in enumerate(t,1):
                if pat.lower() in l.lower():
                    if not hit: print('###',p.replace('\\','/')); hit=True
                    print(' ',i,l.strip()[:200]); cnt+=1
                    if cnt>90: break
            if cnt>90: break
        if cnt>90: break

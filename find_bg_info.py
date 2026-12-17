import os,re
root='dafit_src/sources'
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if 'CRPWatchFaceBackgroundInfo' in t and ('new CRPWatchFaceBackgroundInfo' in t or 'sendWatchFaceBackground' in t):
            print('###',p.replace('\\','/'))
            for i,l in enumerate(t.splitlines(),1):
                if 'CRPWatchFaceBackgroundInfo' in l or 'sendWatchFaceBackground' in l or 'compressionType' in l.lower():
                    print(i,l.strip()[:200])

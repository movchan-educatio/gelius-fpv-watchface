import re,os
root='dafit_src/sources'
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if 'sendWatchFaceBackground' in t or 'WatchFaceBackground' in t:
            print('###',p.replace('\\','/'),len(t))

import os,re
root='dafit_src/sources'
targets=['sendWatchFaceBackground','sendWatchFace(', 'sendWatchFaceLayout', 'CRPWatchFaceBackgroundInfo', 'SIFLI','sifli']
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        hits=[k for k in targets if k in t]
        if hits and ('n3/a.java' not in p):
            print(p.replace('\\','/'), len(t), hits)

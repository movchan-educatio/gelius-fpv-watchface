import os,re
root='dafit_src/sources'
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        t=open(p,encoding='utf-8',errors='ignore').read()
        if re.search(r'setWatchFaceStore|setMcuPlatform|getIs_faces|setFaceNumber', t):
            print('###',p.replace('\\','/'))
            for i,l in enumerate(t.splitlines(),1):
                if re.search(r'setWatchFaceStore|setMcuPlatform|getIs_faces|setFaceNumber|is_faces|watchFaceStore', l):
                    print(' ',i,l.strip()[:180])

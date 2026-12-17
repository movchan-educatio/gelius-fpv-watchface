import json,os,re
# search all text files on desktop for FPV HUD watchface prompt references, excluding huge dirs
root=r'C:\Users\USER_UA\Desktop'
pats=['cyber','HUD','FPV','466','watchface','Amazwatch']
skip=['node_modules','.git','dafit_src','jadx','SiFli-SDK','bt_capture','AppData','site-packages','gelius-watchface']
for dp,dn,fn in os.walk(root):
    if dp.count(os.sep)-root.count(os.sep)>3: dn[:]=[]; continue
    if any(x in dp for x in skip): dn[:]=[]; continue
    for f in fn:
        if not f.lower().endswith(('.md','.txt','.json','.py')): continue
        p=os.path.join(dp,f)
        if os.path.getsize(p)>500000: continue
        try: t=open(p,encoding='utf-8',errors='ignore').read()
        except: continue
        if ('466' in t and ('HUD' in t or 'hud' in t)) or ('FPV' in t and 'watchface' in t.lower()):
            print(p, len(t))

import os,re
for root,dirs,files in os.walk('.'):
    if any(x in root for x in ['\\.git','dafit_src','apk_analysis','SiFli-SDK','bt_capture','jadx']): continue
    for f in files:
        if f.endswith(('.rs','.py','.md','.txt','.json')) and os.path.getsize(os.path.join(root,f))<2_000_000:
            p=os.path.join(root,f)
            try: t=open(p,encoding='utf-8',errors='ignore').read()
            except: continue
            if 'parse_animation' in t or 'eZIP-A' in t or 'ezipa' in t.lower():
                print(p, os.path.getsize(p))

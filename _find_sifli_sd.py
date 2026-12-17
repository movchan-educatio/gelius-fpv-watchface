import os,re
root='dafit_src/sources'
# find classes mentioning sifli_sd or 6473 or SifliSd or 'sd' uuid
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith('.java'): continue
        p=os.path.join(dp,f)
        try: t=open(p,encoding='utf-8',errors='ignore').read()
        except: continue
        if re.search(r'sifli|SIFLI|Sifli',t) and ('sd' in f.lower() or 'ble' in t.lower() or 'gatt' in t.lower() or 'Service' in f):
            if any(k in t for k in ['6473','0200-6473','0x0200','sifli_sd','SifliSd','696c666973','images_fs','dynamic_bg']):
                print(p, len(t))

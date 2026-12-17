import os,re
pkgs=['f4','x4','q4','j4','u4','c5','f5','i4','v3','v']
root='dafit_src/sources'
for pk in pkgs:
    d=os.path.join(root,pk)
    if not os.path.isdir(d): continue
    for f in sorted(os.listdir(d)):
        if not f.endswith('.java'): continue
        t=open(os.path.join(d,f),encoding='utf-8',errors='ignore').read()
        strs=set(re.findall(r'"([^"\\]{2,40})"', t))
        keys=[s for s in strs if re.search(r'[0-9a-f]{4}|sifli|sd|image|file|bg|face|ota|dfu|pkt|buf|write|read', s, re.I)]
        if keys:
            print(f"{pk}/{f}: {sorted(keys)[:25]}")

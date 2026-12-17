import os,re
pat=re.compile(r'CompressionType\.SIFLI|SIFLI|sifliEzipUtil|x3\.d|new d\(\)')
for root,dirs,files in os.walk('dafit_src/sources'):
    for f in files:
        if not f.endswith('.java'): continue
        p=os.path.join(root,f)
        try: t=open(p,encoding='utf-8',errors='ignore').read()
        except: continue
        if 'SIFLI' in t or 'sifliEzipUtil' in t:
            hits=[l.strip() for l in t.splitlines() if 'SIFLI' in l or 'sifliEzipUtil' in l]
            print(p, ' | '.join(hits[:6])[:300])

import os, re, sys
sys.stdout.reconfigure(encoding="utf-8")
root="dafit_src/sources"
hits=[]
for dp,dn,fn in os.walk(root):
    for f in fn:
        if not f.endswith(".java"): continue
        p=os.path.join(dp,f)
        try: t=open(p,encoding="utf-8",errors="ignore").read()
        except: continue
        if re.search(r"sifli", t, re.I):
            hits.append((p.count("Sifli")+p.count("sifli"), p.replace("dafit_src\\sources\\","")))
hits.sort(reverse=True)
print(len(hits))
for c,p in hits[:120]: print(c,p)

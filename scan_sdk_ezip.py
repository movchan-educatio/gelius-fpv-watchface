import os,re
root='SiFli-SDK'
hits=[]
for dp,dn,fn in os.walk(root):
    if any(x in dp for x in ['.git','\\build','\\external\\']): continue
    for f in fn:
        if not f.endswith(('.c','.h','.cpp','.hpp','.md','.py','.rs')): continue
        p=os.path.join(dp,f)
        try: t=open(p,encoding='utf-8',errors='ignore').read()
        except: continue
        if re.search(r'ezip', t, re.I):
            for i,l in enumerate(t.splitlines(),1):
                if re.search(r'anim|frame|400|0x50|5000|ezip.*(decode|open|init|draw|src)', l, re.I):
                    hits.append((p,i,l.strip()[:180]))
for p,i,l in hits[:200]: print(f'{p}:{i}: {l}')
print('total hits',len(hits))

import os
for f in ['d4/f.java','com/crrepa/a0/b.java','u3/e.java','u3/f.java']:
    p=os.path.join('dafit_src','sources',f)
    if not os.path.exists(p): print('MISSING',f); continue
    t=open(p,encoding='utf-8',errors='ignore').read()
    print('='*25,f,len(t))
    print(t[:7000])

import os
for f in ['com/crrepa/a0/a.java','l1/b1.java','l1/e1.java','l1/s.java','l1/c1.java']:
    p=os.path.join('dafit_src','sources',f)
    if not os.path.exists(p): print('MISSING',f); continue
    t=open(p,encoding='utf-8',errors='ignore').read()
    print('='*30,f,len(t))
    print(t[:9000])

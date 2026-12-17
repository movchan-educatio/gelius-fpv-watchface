import os,re
for f in ['x3/d.java','x3/a.java','x3/b.java','x3/c.java','u3/a.java','u3/b.java','k0/f.java']:
    p=os.path.join('dafit_src','sources',f)
    if os.path.exists(p):
        t=open(p,encoding='utf-8',errors='ignore').read()
        print('='*20,f,len(t))
        print(t[:6000])

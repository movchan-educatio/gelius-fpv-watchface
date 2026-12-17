import os
def show(path, a=1, b=140):
    p=os.path.join('dafit_src','sources',path)
    if not os.path.exists(p): print('MISSING',path); return
    lines=open(p,encoding='utf-8',errors='ignore').read().splitlines()
    print('='*20,path,f'lines {a}-{b} of {len(lines)}')
    for i in range(a-1,min(b,len(lines))): print(f'{i+1}: {lines[i]}')
show('com/crrepa/k0/f.java',1,200)

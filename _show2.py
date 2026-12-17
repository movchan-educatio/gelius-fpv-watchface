import os
def show(path, a=1, b=80):
    p=os.path.join('dafit_src','sources',path)
    lines=open(p,encoding='utf-8',errors='ignore').read().splitlines()
    print('='*20,path,f'lines {a}-{b} of {len(lines)}')
    for i in range(a-1,min(b,len(lines))): print(f'{i+1}: {lines[i]}')
show('g3/o0.java',1,160)
show('n3/a.java',1380,1470)
show('l0/d.java',2190,2235)
show('s2/l0.java',80,140)

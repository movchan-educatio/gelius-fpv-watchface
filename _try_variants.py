from PIL import Image, ImageDraw
import subprocess, pathlib, struct
base=pathlib.Path('test_ezip/variants'); base.mkdir(exist_ok=True)
def mk(name,n,dur,loop):
    frames=[]
    for i in range(n):
        im=Image.new('RGB',(48,48),(0,0,0)); d=ImageDraw.Draw(im); d.rectangle((4+i*6,8,22+i*6,40), fill=(0,255,0) if i%2==0 else (255,60,0)); frames.append(im)
    p=base/(name+'.gif'); frames[0].save(p, save_all=True, append_images=frames[1:], duration=dur, loop=loop, disposal=2)
    out=base/name; out.mkdir(exist_ok=True)
    r=subprocess.run([r'sdk_refs\ezip.exe','-convert',str(p),'-binfile','2','-rgb565','-chip','sf56x','-outdir',str(out)],capture_output=True,text=True)
    files=list(out.rglob('*'))
    print(name,'n',n,'dur',dur,'loop',loop,'rc',r.returncode,'files',[(f.name,f.stat().st_size) for f in files if f.is_file()])
    for f in files:
        if f.is_file():
            b=f.read_bytes(); print('  top:',b[:48].hex(' '))
mk('n3_d200_l2',3,200,2)
mk('n5_d50_l1',5,50,1)
mk('n4_d100_l0',4,100,0)

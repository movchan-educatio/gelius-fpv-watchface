import subprocess, os, struct
for chip in ['sf55x','sf56x','sf52x']:
    d=f'test_ezip/chip_{chip}'
    os.makedirs(d, exist_ok=True)
    r=subprocess.run([r'sdk_refs\ezip.exe','-convert','frames_hud\hud_static_rgba.png','-binfile','2','-rgb565','-chip',chip,'-outdir',d],capture_output=True,text=True)
    files=[f for f in os.listdir(d) if f.endswith('.bin')]
    if files:
        p=os.path.join(d,files[0])
        b=open(p,'rb').read()
        res_hdr=struct.unpack_from("<I",b,0)[0]
        fmt=res_hdr&0x1f
        stream=b[4:]
        control=struct.unpack_from(">B",stream,5)[0]
        print(f'{chip}: size={len(b)} fmt={fmt} control={control:#04x} head={b[:12].hex(" ")}')
    else:
        print(f'{chip}: no .bin file')

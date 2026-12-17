import struct
f=open("capture_analysis/moy_user_bg.bin","rb").read()
def show(a,b,label):
    print(f"--- {label} [{a}:{b}] len={b-a}")
    for i in range(a,b,16):
        c=f[i:i+16]; print(f"{i:06x}  {c.hex(' '):<47}  {''.join(chr(x) if 32<=x<127 else '.' for x in c)}")
show(492,628,"chunk-1 (492..628)")
show(628,760,"chunk0 start")
show(960,1088,"chunk2")
show(2284,2420,"chunk13 start")
show(206856,207120,"last chunk")

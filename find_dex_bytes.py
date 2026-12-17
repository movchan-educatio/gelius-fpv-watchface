import zipfile
z=zipfile.ZipFile(r"apk_analysis\dafit.apk")
for name in ["classes.dex","classes2.dex"]:
    data=z.read(name)
    for pat in [b"sifli", b"696c666973", b"7369666c", b"00000200", b"00000002", b"6473"]:
        idx=0; cnt=0
        while True:
            idx=data.find(pat, idx)
            if idx<0: break
            cnt+=1
            if cnt<=6:
                chunk=data[max(0,idx-60):idx+100]
                print(name, pat, idx, chunk.replace(b"\x00",b".")[:160])
            idx+=1
        print(name, pat, "count", cnt)

import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
for n in ("lib/arm64-v8a/libezip.so","lib/armeabi-v7a/libezip.so"):
    d=z.read(n)
    ss=sorted(set(m.group().decode("latin1") for m in re.finditer(rb"[\x20-\x7e]{4,}", d)))
    print("====",n,len(ss))
    for s in ss[:250]: print(s)

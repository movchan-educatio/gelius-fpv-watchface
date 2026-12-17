import zipfile, re
z=zipfile.ZipFile("apk_analysis/dafit.apk")
d=z.read("lib/arm64-v8a/libezip.so")
for m in re.finditer(rb"Java_com_sifli_ezip_sifliEzipUtil_[A-Za-z0-9_]+", d): print(m.group().decode())
# also search classes.dex for sifliEzipUtil method names
for dn in ("classes.dex","classes2.dex"):
    dex=z.read(dn)
    for m in re.finditer(rb"sifliEzipUtil[A-Za-z0-9_/;]*", dex): print(dn, m.group().decode('latin1'))

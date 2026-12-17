import struct, glob
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d = open(p, "rb").read()
print("size", len(d))
pos = 0
for i in range(12):
    if pos + 4 > len(d): break
    ln = struct.unpack_from(">I", d, pos)[0]
    rec = d[pos+4:pos+4+ln]
    print(i, "pos", pos, "len", ln, "rec", rec[:40].hex(" "))
    pos += 4 + ln
print("end pos", pos)

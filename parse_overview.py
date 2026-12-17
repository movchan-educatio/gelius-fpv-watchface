import struct, glob, collections, datetime, re
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d = open(p, "rb").read()
recs = []
pos = 0
while pos + 4 <= len(d):
    ln = struct.unpack_from(">I", d, pos)[0]
    if ln == 0 or pos + 4 + ln > len(d):
        print("bad len", ln, "at", pos); break
    rec = d[pos+4:pos+4+ln]
    sec, usec = struct.unpack_from(">II", rec, 0)
    typ = rec[8]
    payload = rec[9:]
    recs.append((sec, usec, typ, payload))
    pos += 4 + ln
print("records", len(recs), "end", pos, "of", len(d))
print("types", collections.Counter(r[2] for r in recs))
t0 = recs[0][0] + recs[0][1]/1e6
t1 = recs[-1][0] + recs[-1][1]/1e6
print("time UTC", datetime.datetime.utcfromtimestamp(t0), "->", datetime.datetime.utcfromtimestamp(t1), "dur", round(t1-t0,1))
print("local +2", datetime.datetime.utcfromtimestamp(t0+7200), "->", datetime.datetime.utcfromtimestamp(t1+7200))
raw = d
for pat, name in [(bytes.fromhex("adf2070509f3"), "MAC rev"), (bytes.fromhex("f3090507f2ad"), "MAC"), (b"GP-SW010", "name"), (b"FEEA", "FEEA"), (b"feea", "feea"), (b"sifli", "sifli")]:
    idxs = [m.start() for m in re.finditer(re.escape(pat), raw)]
    print(name, len(idxs), idxs[:5])
print("first 5 recs types/data:")
for r in recs[:5]:
    print(r[2], r[3].hex(" "))

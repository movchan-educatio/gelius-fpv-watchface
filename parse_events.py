import struct, glob, collections, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d = open(p, "rb").read()
recs = []
pos = 0
while pos + 4 <= len(d):
    ln = struct.unpack_from(">I", d, pos)[0]
    rec = d[pos+4:pos+4+ln]
    sec, usec = struct.unpack_from(">II", rec, 0)
    recs.append((sec + usec/1e6, rec[8], rec[9:]))
    pos += 4 + ln

def mac(b): return ":".join(f"{x:02X}" for x in b[::-1])
handles = collections.Counter()
acl = []
for t, typ, pl in recs:
    if typ in (2,3):
        if len(pl) < 4: continue
        h = int.from_bytes(pl[0:2], "little")
        ln = int.from_bytes(pl[2:4], "little")
        hconn = h & 0x0FFF
        handles[(typ, hconn)] += 1
        acl.append((t, typ, h, pl[4:4+ln]))
print("ACL handle/props counts:", handles)
# HCI event summary
evs = collections.Counter()
le_meta = collections.Counter()
for t, typ, pl in recs:
    if typ == 1 and pl:
        ev = pl[0]; plen = pl[1] if len(pl)>1 else 0
        evs[ev] += 1
        if ev == 0x3e and len(pl) > 2:
            le_meta[pl[2]] += 1
            if pl[2] in (0x01, 0x0a):
                print("LE meta", hex(pl[2]), f"t={t:.3f}", pl.hex(" "))
                if pl[2] == 0x01 and len(pl) >= 19:
                    print("  status", pl[3], "handle", int.from_bytes(pl[4:6],"little") & 0xfff, "role", pl[6], "peer", mac(pl[9:15]))
            if pl[2] == 0x02:
                pass
        if ev in (0x05, 0x04, 0x08, 0x0e, 0x0f, 0x10, 0x13, 0x30, 0x38):
            pass
print("event codes:", {hex(k):v for k,v in sorted(evs.items())})
print("LE meta:", {hex(k):v for k,v in sorted(le_meta.items())})
# vendor types fc/fd sample
for typ in (0xfc, 0xfd):
    ex = [(t,pl) for t,ty,pl in recs if ty==typ][:3]
    print("vendor", hex(typ), len(ex), [(round(t,1), pl[:60].hex(" ")) for t,pl in ex])
# ad reports with watch
def parse_ad(data):
    i=0; out={}
    while i < len(data):
        l=data[i]
        if l==0: break
        typ=data[i+1]; val=data[i+2:i+1+l]; out.setdefault(typ,[]).append(val); i += 1+l
    return out
print("\nADV reports with watch name/MAC:")
for t, typ, pl in recs:
    if typ==1 and len(pl)>2 and pl[0]==0x3e and pl[2]==0x02 and len(pl)>=12:
        # LE Advertising Report: num_reports at pl[3], then event_type, addr_type, addr...
        body = pl[3:]
        if not body: continue
        nreports = body[0]; off=1
        for _ in range(nreports):
            if off+9 > len(body): break
            evtype = body[off]; atype = body[off+1]; addr = body[off+2:off+8]; dlen = body[off+8]; data = body[off+9:off+9+dlen]
            rssi = body[off+9+dlen] if off+9+dlen < len(body) else 0
            off += 10 + dlen
            ad = parse_ad(data)
            nm = b"".join(ad.get(0x09,[])+ad.get(0x08,[]))
            if b"GP-SW" in nm or addr == bytes.fromhex("adf2070509f3"):
                print(f"t={t:.3f} evtype={evtype} addr={mac(addr)} rssi={rssi} name={nm!r} data={data.hex(' ')}")

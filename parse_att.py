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
t0 = recs[0][0]
def ts(t): return datetime.datetime.utcfromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]

acl_count = collections.Counter()
att_by_dir = {2: collections.Counter(), 3: collections.Counter()}
samples = {}
frames = []
for t, typ, pl in recs:
    if typ not in (2,3): continue
    h = int.from_bytes(pl[0:2], "little") & 0xfff
    ln = int.from_bytes(pl[2:4], "little")
    body = pl[4:4+ln]
    if h != 74:
        continue
    if len(body) < 4: continue
    l2len, cid = struct.unpack_from("<HH", body, 0)
    l2 = body[4:4+l2len]
    if cid != 4: 
        acl_count[("nonATT", cid, typ)] += 1
        continue
    if not l2: continue
    op = l2[0]
    att_by_dir[typ][op] += 1
    if op not in samples: samples[op] = l2[:60].hex(" ")
    frames.append((t, typ, op, l2))
print("ATT opcodes by direction(type):")
for typ in (2,3):
    print(typ, {f"0x{k:02x}":v for k,v in sorted(att_by_dir[typ].items())})
    print("  samples:", {f"0x{k:02x}": samples.get(k) for k in sorted(att_by_dir[typ])})
print("nonATT:", acl_count)
print("frames", len(frames))
# print first 40 frames around connection start
start = frames[0][0]
print("first frame at", ts(start))
for t, typ, op, l2 in frames[:30]:
    print(f"{t-t0:8.3f} {'OUT' if typ==2 else 'IN '} {l2.hex(' ')[:150]}")

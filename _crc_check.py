import struct
def crc_mpeg2(data, crc=0xFFFFFFFF):
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return crc

f=open("capture_analysis/moy_user_bg.bin","rb").read()
print("len", len(f), "tail16:", f[-16:].hex(' '))
body=f[:-4]; tail_be=struct.unpack_from(">I", f, len(f)-4)[0]; tail_le=struct.unpack_from("<I", f, len(f)-4)[0]
calc=crc_mpeg2(body)
print(f"last4 as BE={tail_be:#010x} LE={tail_le:#010x} calc_crc_mpeg2(first {len(body)})={calc:#010x}")
print("match BE:", tail_be==calc, "match LE:", tail_le==calc)

# Try standard zlib crc32 / crc32c too just in case
import zlib
print(f"zlib crc32={zlib.crc32(body)&0xffffffff:#010x}")

# What about eZIP internal declared size & structure
print("head16:", f[:16].hex(' '))
print("declared BE @4:", struct.unpack_from(">I", f, 4)[0], "file len:", len(f), "minus4:", len(f)-4)

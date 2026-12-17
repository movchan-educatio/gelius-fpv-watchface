"""Port of EZIPr shared-Huffman eZIP decoder (https://github.com/candux/EZIPr) to Python.
Decodes SiFli eZIP shared-Huffman static resources (control high nibble 0x40).
"""
import struct, sys, zlib
from pathlib import Path

LENGTH_BASE = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258]
LENGTH_EXTRA = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0]
DISTANCE_BASE = [1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577]
DISTANCE_EXTRA = [0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13]
CODE_LENGTH_ORDER = [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15]


class BitReader:
    def __init__(self, data):
        self.data = data
        self.bit_position = 0

    def peek_bits(self, count):
        start = self.bit_position // 8
        shift = self.bit_position % 8
        word = 0
        for n in range(3):
            if start + n < len(self.data):
                word |= self.data[start + n] << (8 * n)
        available = max(0, (len(self.data) - start) * 8 - shift)
        return (word >> shift) & ((1 << count) - 1), available

    def read_bits(self, count):
        value, available = self.peek_bits(count)
        if available < count:
            raise ValueError("bit stream ended unexpectedly")
        self.bit_position += count
        return value

    def align_byte(self):
        self.bit_position = (self.bit_position + 7) & ~7

    def align_four_bytes(self):
        self.align_byte()
        byte_pos = (self.bit_position // 8 + 3) & ~3
        self.bit_position = byte_pos * 8

    def read_aligned_bytes(self, count):
        start = self.bit_position // 8
        end = start + count
        if end > len(self.data):
            raise ValueError("aligned bytes truncated")
        b = self.data[start:end]
        self.bit_position = end * 8
        return b


def reverse_bits(code, length):
    r = 0
    for _ in range(length):
        r = (r << 1) | (code & 1)
        code >>= 1
    return r


class HuffmanTree:
    def __init__(self, lengths):
        ml = max(lengths) if lengths else 0
        if ml == 0 or ml > 15:
            raise ValueError(f"invalid code lengths max={ml}")
        self.max_length = ml
        counts = [0] * (ml + 1)
        for l in lengths:
            if l > 0:
                counts[l] += 1
        next_code = [0] * (ml + 1)
        code = 0
        for bits in range(1, ml + 1):
            code = (code + counts[bits - 1]) << 1
            if code + counts[bits] > (1 << bits):
                raise ValueError("over-subscribed Huffman code lengths")
            next_code[bits] = code
        symbols = [(0, 0)] * (1 << ml)
        for symbol, length in enumerate(lengths):
            if length == 0:
                continue
            c = next_code[length]
            rev = reverse_bits(c, length)
            for pos in range(rev, 1 << ml, 1 << length):
                symbols[pos] = (symbol, length)
            next_code[length] = c + 1
        self.symbols = symbols

    def decode(self, reader):
        bits, available = reader.peek_bits(self.max_length)
        symbol, length = self.symbols[bits]
        if length != 0 and length <= available:
            reader.bit_position += length
            return symbol
        if available < self.max_length:
            raise ValueError("Huffman bit stream ended unexpectedly")
        raise ValueError(f"invalid shared-Huffman code at bit {reader.bit_position} peek={bits:x}")


def read_dynamic_trees(reader):
    literal_count = reader.read_bits(5) + 257
    distance_count = reader.read_bits(5) + 1
    code_length_count = reader.read_bits(4) + 4
    if literal_count > 288 or distance_count > 32:
        raise ValueError("shared-Huffman table dimensions are invalid")
    code_lengths = [0] * 19
    for idx in CODE_LENGTH_ORDER[:code_length_count]:
        code_lengths[idx] = reader.read_bits(3)
    cl_tree = HuffmanTree(code_lengths)
    total = literal_count + distance_count
    lengths = []
    while len(lengths) < total:
        sym = cl_tree.decode(reader)
        if 0 <= sym <= 15:
            lengths.append(sym)
        elif sym == 16:
            prev = lengths[-1]
            repeat = reader.read_bits(2) + 3
            lengths.extend([prev] * repeat)
        elif sym == 17:
            repeat = reader.read_bits(3) + 3
            lengths.extend([0] * repeat)
        elif sym == 18:
            repeat = reader.read_bits(7) + 11
            lengths.extend([0] * repeat)
        else:
            raise ValueError("invalid code-length symbol")
        if len(lengths) > total:
            raise ValueError("Huffman code lengths exceed table")
    lit_tree = HuffmanTree(lengths[:literal_count])
    dist_tree = HuffmanTree(lengths[literal_count:])
    return lit_tree, dist_tree, dict(lit=literal_count, dist=distance_count, clc=code_length_count)


def decode_shared_huffman(data, block_offsets, raw_offset, max_output=64 * 1024 * 1024):
    reader = BitReader(data)
    lit_tree, dist_tree, dims = read_dynamic_trees(reader)
    table_bits = reader.bit_position
    reader.align_four_bytes()
    out = bytearray()
    block_info = []
    for i, expected in enumerate(block_offsets):
        actual = raw_offset + reader.bit_position // 8
        if actual != expected:
            raise ValueError(f"block {i} starts at {actual}, table declares {expected}")
        final = reader.read_bits(1)
        btype = reader.read_bits(2)
        start_out = len(out)
        if btype == 0:
            reader.align_byte()
            hdr = reader.read_aligned_bytes(4)
            length = hdr[0] | (hdr[1] << 8)
            complement = hdr[2] | (hdr[3] << 8)
            if length != (~complement) & 0xffff:
                raise ValueError("stored block length complement mismatch")
            out.extend(reader.read_aligned_bytes(length))
        elif btype in (1, 2):
            while True:
                sym = lit_tree.decode(reader)
                if sym < 256:
                    out.append(sym)
                elif sym == 256:
                    break
                else:
                    idx = sym - 257
                    if idx >= len(LENGTH_BASE):
                        raise ValueError("invalid length symbol")
                    length = LENGTH_BASE[idx] + (reader.read_bits(LENGTH_EXTRA[idx]) if LENGTH_EXTRA[idx] else 0)
                    dsym = dist_tree.decode(reader)
                    if dsym >= len(DISTANCE_BASE):
                        raise ValueError("invalid distance symbol")
                    dist = DISTANCE_BASE[dsym] + (reader.read_bits(DISTANCE_EXTRA[dsym]) if DISTANCE_EXTRA[dsym] else 0)
                    if dist == 0 or dist > len(out):
                        raise ValueError(f"back-reference out of range dist={dist} outlen={len(out)}")
                    for _ in range(length):
                        out.append(out[-dist])
                if len(out) > max_output:
                    raise ValueError("output limit exceeded")
        else:
            raise ValueError("reserved shared-Huffman block type")
        reader.align_four_bytes()
        should_be_final = (i + 1 == len(block_offsets))
        if bool(final) != should_be_final:
            raise ValueError(f"final flag mismatch block {i}: final={final} expected={should_be_final}")
        block_info.append((i, actual, btype, len(out) - start_out, reader.bit_position // 8 + raw_offset))
    return bytes(out), dict(dims=dims, table_bytes=(table_bits + 7) // 8, blocks=block_info,
                            end_offset=raw_offset + (reader.bit_position + 7) // 8)


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def unfilter(data, width, height, bpp, block_rows, has_filters=True):
    stride = width * bpp
    row_len = stride + (1 if has_filters else 0)
    expected = height * row_len
    if len(data) != expected:
        print(f"WARNING: inflated len {len(data)} != expected {expected}")
    pixels = bytearray(height * stride)
    if not has_filters:
        n = min(len(data), len(pixels))
        pixels[:n] = data[:n]
        return bytes(pixels)
    filters_used = {}
    for row in range(height):
        is_ = row * row_len
        if is_ >= len(data):
            break
        f = data[is_]
        filters_used[f] = filters_used.get(f, 0) + 1
        if f > 4:
            raise ValueError(f"unknown filter {f} on row {row}")
        avail = min(len(data) - (is_ + 1), stride)
        first_in_block = (row % block_rows == 0)
        for col in range(avail):
            raw = data[is_ + 1 + col]
            oi = row * stride + col
            left = pixels[oi - bpp] if col >= bpp else 0
            up = 0 if first_in_block else pixels[oi - stride]
            up_left = 0 if (first_in_block or col < bpp) else pixels[oi - stride - bpp]
            if f == 0:
                val = raw
            elif f == 1:
                val = (raw + left) & 0xff
            elif f == 2:
                val = (raw + up) & 0xff
            elif f == 3:
                val = (raw + ((left + up) // 2)) & 0xff
            else:
                val = (raw + paeth(left, up, up_left)) & 0xff
            pixels[oi] = val
    print("PNG filter bytes used per row:", filters_used)
    return bytes(pixels)


def argb565_to_rgba(pixels, width, height):
    out = bytearray(width * height * 4)
    for i in range(width * height):
        lo = pixels[i * 3]
        hi = pixels[i * 3 + 1]
        a = pixels[i * 3 + 2]
        v = lo | (hi << 8)  # little-endian RGB565
        r5 = (v >> 11) & 0x1f
        g6 = (v >> 5) & 0x3f
        b5 = v & 0x1f
        r = (r5 << 3) | (r5 >> 2)
        g = (g6 << 2) | (g6 >> 4)
        b = (b5 << 3) | (b5 >> 2)
        out[i * 4:i * 4 + 4] = bytes((r, g, b, a))
    return bytes(out)


def decode_file(path, out_png=None, out_raw=None):
    f = Path(path).read_bytes()
    res_hdr = struct.unpack_from("<I", f, 0)[0]
    fmt = res_hdr & 0x1f
    w = (res_hdr >> 10) & 0x7ff
    h = (res_hdr >> 21) & 0x7ff
    print(f"resource header: format={fmt} w={w} h={h} size={len(f)}")
    stream = f[4:]
    declared_size, control, depth, block_rows_hdr, flags, sw, sh, filt = struct.unpack_from(">IBBBBHHB", stream, 0)
    filter_mode = filt & 0x0f
    print(f"stream: declared_size={declared_size} control={control:#04x} depth={depth} block_rows_hdr={block_rows_hdr} flags={flags} "
          f"w={sw} h={sh} filter_mode={filter_mode} palette={stream[13]} trailer={stream[declared_size:].hex(' ')}")
    if control & 0xf0 == 0x40:
        container = stream[16:declared_size]
        block_rows, block_count = struct.unpack_from(">HH", container, 0)
        table_size = (block_count + 1) * 4
        raw_offset = 16 + table_size
        block_offsets = list(struct.unpack_from(">" + "I" * block_count, stream, 20))
        raw_stream = stream[raw_offset:declared_size]
        print(f"shared-Huffman: block_rows={block_rows} block_count={block_count} raw_offset={raw_offset} raw_len={len(raw_stream)}")
        inflated, info = decode_shared_huffman(raw_stream, block_offsets, raw_offset)
        print(f"decoded dims={info['dims']} table_bytes={info['table_bytes']} end_offset={info['end_offset']} inflated={len(inflated)}")
        print("first blocks:", info['blocks'][:4], "... last:", info['blocks'][-2:])
        # CRC trailer check
        trailer = stream[declared_size:declared_size + 4]
        if len(trailer) == 4:
            stored = struct.unpack("<I", trailer)[0]
            calc = zlib.crc32(stream[:declared_size]) & 0xffffffff
            print(f"inner CRC32 stored={stored:08x} calc={calc:08x} match={stored == calc}")
        bpp = 3 if (control & 0x0f) == 12 else (2 if (control & 0x0f) == 8 else (4 if (control & 0x0f) == 6 else 3))
        pixels = unfilter(inflated, sw, sh, bpp, block_rows, filter_mode != 1)
        if out_raw:
            Path(out_raw).write_bytes(pixels)
        if out_png and (control & 0x0f) == 12:
            from PIL import Image
            rgba = argb565_to_rgba(pixels, sw, sh)
            img = Image.frombuffer("RGBA", (sw, sh), rgba, "raw", "RGBA", 0, 1)
            img.save(out_png)
            print("saved", out_png)
            # composite on black and save too
            bg = Image.new("RGBA", (sw, sh), (0, 0, 0, 255))
            bg.alpha_composite(img)
            bg.convert("RGB").save(str(out_png).replace(".png", "_onblack.png"))
        elif out_png and (control & 0x0f) == 6:
            from PIL import Image
            out = bytearray(sw * sh * 4)
            for i in range(sw * sh):
                b, g, r, a = pixels[i * 4:i * 4 + 4]
                out[i * 4:i * 4 + 4] = bytes((r, g, b, a))
            Image.frombuffer("RGBA", (sw, sh), bytes(out), "raw", "RGBA", 0, 1).save(out_png)
        return pixels, info
    else:
        raise ValueError(f"not shared-Huffman (control={control:#x})")


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "capture_analysis/moy_user_bg.bin"
    out_png = sys.argv[2] if len(sys.argv) > 2 else "capture_analysis/moy_user_bg_decoded.png"
    out_raw = sys.argv[3] if len(sys.argv) > 3 else "capture_analysis/moy_user_bg_pixels.bin"
    decode_file(src, out_png, out_raw)

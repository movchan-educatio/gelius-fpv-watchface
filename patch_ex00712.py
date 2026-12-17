"""Patch the stock ex00712 watchface module: add 4 animated propeller lv_img children.

Adds position-independent Thumb-2 code appended to PH1 (vaddr 0x3a18):
  prop_init   - creates 4 prop lv_img (prop.bin), pivots, aligns on bg, sends to
                background, starts infinite lv_anim rotating lv_img_set_angle.
  prop_deinit - stops animations, deletes prop objects, clears state, returns
                ("ex00712" string ptr, r3=0x54) for the stock dlmodule_free_user_data call.

Patches:
  file 0x1aa0 (vaddr 0x1c20): BL prop_init        (replaces tail call sub_0e7d,
                                                    prop_init calls sub_0e7d itself)
  file 0x11b6 (vaddr 0x1336): BL prop_deinit + NOP (before GOT[0x54] free call)
  file 0x357c..0x357f: zero p_clk_00712 BSS slot
  PH1 p_filesz/p_memsz extended to cover appended block.
"""
import os, struct, sys
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_WRAPPED = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "installer", "ex00712.so")
OUT_DIR = os.path.join(ROOT, "fpv_face", "build")
os.makedirs(OUT_DIR, exist_ok=True)

VADDR_BASE = 0x3a18       # appended block vaddr
FILE_APPEND = 0x3894      # raw template size / append offset
PH1_OFF = 0x3428
VADDR_BASE_PH1 = 0x35ac
GOT_BASE = 0x362c
MODNAME_VADDR = 0x359e    # "ex00712"
SUB_0E7D = 0x0e7d         # thumb entry (bit0 set) for update-hands init helper
PROP_PATH = "/dynamic_app/watchface/ex00712/ezip/ex00712_c7_prop.bin"
# prop centres (bg coords): TL (200,200), TR (266,200), BL (200,266), BR (266,266)
# 128x128 sprite -> TOP_LEFT offsets (x, y, start_angle, end_angle): diagonal pairs opposite spin
# (x, y, start_angle, end_angle) in 0.1 deg, kept in [0, 3600] (lv_img_set_angle
# accepts negative remainders too, but staying non-negative avoids any ambiguity);
# decreasing angle = counter-clockwise. Diagonal pairs run opposite.
PROPS = [
    (136, 136, 0, 3600),     # TL clockwise
    (202, 136, 3600, 0),     # TR counter-clockwise
    (136, 202, 3600, 0),     # BL counter-clockwise
    (202, 202, 0, 3600),     # BR clockwise
]
ANIM_TIME_MS = 700

# .so layout patches (vaddr -> file offset): stock constants to replace for shrunk widgets
# Clock digit x constants [286,309,350,373] -> [294,313,346,364] (y stays 218)
CLOCK_DIGIT_X_OLD = [286, 309, 350, 373]
CLOCK_DIGIT_X_NEW = [294, 313, 346, 364]
# Steps container align (TOP_LEFT) x/y: (279,295) -> (270,290) in init + update
STEPS_X_OLD, STEPS_Y_OLD = 279, 295
STEPS_X_NEW, STEPS_Y_NEW = 270, 290
# Weather icon align x: (251,345) -> (275,290)
WEATHER_X_OLD, WEATHER_X_NEW = 251, 275

ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)


def asm(text: str, addr: int) -> bytes:
    enc, cnt = ks.asm(text, addr=addr)
    b = bytes(enc)
    if cnt != 1:
        raise RuntimeError(f"keystone failed/ambiguous: {text!r}")
    return b


def crc32_mpeg2(data: bytes, crc: int = 0xFFFFFFFF) -> int:
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


def wrap_for_transfer(data: bytes) -> bytes:
    if len(data) >= 8 and len(data) % 4 == 0:
        if struct.unpack("<I", data[-4:])[0] == crc32_mpeg2(data[:-4]):
            data = data[:-4]
    pad = (-len(data)) % 4
    body = data + b"\x00" * pad
    return body + struct.pack("<I", crc32_mpeg2(body))


class Emitter:
    def __init__(self, base: int):
        self.base = base
        self.addr = base
        self.items = []
        self.labels = {}
        self.slots = []
        self.pool_addr = None
        self.symbols = {}

    def label(self, name):
        if name in self.labels:
            raise RuntimeError(f"duplicate label {name}")
        self.labels[name] = self.addr

    def new_slot(self, value=None):
        self.slots.append(value)
        return len(self.slots) - 1

    def _add(self, fn):
        addr = self.addr
        ph = asm(fn(False, addr), addr)
        item = {"addr": addr, "fn": fn, "size": len(ph), "ph": ph}
        self.items.append(item)
        self.addr += len(ph)
        return item

    def ins(self, text):
        return self._add(lambda final, a: text)

    def ldr_pc(self, reg, slot):
        def fn(final, a):
            if not final:
                return f"ldr.w {reg}, [pc, #0x80]"
            off = self.pool_addr + 4 * slot - ((a + 4) & ~3)
            if not (0 <= off <= 4095):
                raise RuntimeError(f"literal offset out of range: {off}")
            return f"ldr.w {reg}, [pc, #{off:#x}]"
        return self._add(fn)

    def branch(self, template, label):
        def fn(final, a):
            tgt = self.labels[label] if final else a
            return template.format(t=tgt)
        return self._add(fn)

    def add_pc(self, reg, target):
        """reg = module_base + target (target int vaddr, or symbol name)."""
        slot = self.new_slot(None)
        self.ldr_pc(reg, slot)
        add_addr = self.addr
        self.ins(f"add {reg}, pc")
        self.slots[slot] = ("ADD_PC", add_addr, target)


def build_block():
    e = Emitter(VADDR_BASE)

    # ======================= prop_init =======================
    e.label("prop_init")
    e.ins("push.w {r4-r8, lr}")
    e.ins("sub.w sp, sp, #0x5c")
    e.add_pc("r4", GOT_BASE)              # r4 = GOT base
    e.add_pc("r0", MODNAME_VADDR)         # "ex00712"
    e.ins("mov.w r1, #0x98")
    e.ins("ldr.w r12, [r4, #0xa4]")       # dlmodule_get_user_data
    e.ins("blx r12")
    e.ins("ldr.w r5, [r0, #0]")           # r5 = bg (user_data[0])
    e.add_pc("r8", "state")               # r8 = &state[0]

    for i, (px, py, start_angle, end_angle) in enumerate(PROPS):
        e.ins("mov r0, r5")
        e.ins("movs r1, #0")
        e.ins("ldr.w r12, [r4, #0xc4]")   # lv_img_create
        e.ins("blx r12")
        e.ins("mov r6, r0")               # r6 = img
        # lv_img_set_src(img, PROP_PATH)
        e.ins("mov r0, r6")
        e.add_pc("r1", "path")
        e.ins("ldr.w r12, [r4, #0xb8]")
        e.ins("blx r12")
        # lv_img_set_pivot(img, 64, 64)
        e.ins("mov r0, r6")
        e.ins("movs r1, #64")
        e.ins("movs r2, #64")
        e.ins("ldr.w r12, [r4, #0x6c]")
        e.ins("blx r12")
        # lv_obj_align(img, bg, LV_ALIGN_TOP_LEFT=1, px, py)
        e.ins("mov r0, r6")
        e.ins("mov r1, r5")
        e.ins("movs r2, #1")
        e.ins("mov.w r3, #%d" % px)
        e.ins("mov.w r12, #%d" % py)
        e.ins("str.w r12, [sp]")
        e.ins("ldr.w r12, [r4, #0x1c]")
        e.ins("blx r12")
        # lv_obj_move_background(img)
        e.ins("mov r0, r6")
        e.ins("ldr.w r12, [r4, #0xa0]")
        e.ins("blx r12")
        # lv_anim_init(&a) (a at sp)
        e.ins("mov r0, sp")
        e.ins("ldr.w r12, [r4, #0x10]")
        e.ins("blx r12")
        # a.var = img
        e.ins("str.w r6, [sp, #0x00]")
        # a.exec_cb = lv_img_set_angle (GOT[0x30] holds absolute fn ptr)
        e.ins("ldr.w r12, [r4, #0x30]")
        e.ins("str.w r12, [sp, #0x04]")
        # a.path.cb = lv_anim_path_linear (GOT[0x9c])
        e.ins("ldr.w r12, [r4, #0x9c]")
        e.ins("str.w r12, [sp, #0x10]")
        # a.start = start_angle, a.end = end_angle (lv_anim_t: start@0x18 end@0x1c)
        e.ins("mov.w r12, #%d" % start_angle)
        e.ins("str.w r12, [sp, #0x18]")
        e.ins("mov.w r12, #%d" % end_angle)
        e.ins("str.w r12, [sp, #0x1c]")
        # a.time = ANIM_TIME_MS
        e.ins("mov.w r12, #%d" % ANIM_TIME_MS)
        e.ins("str.w r12, [sp, #0x20]")
        # a.repeat_cnt = 0xffff (infinite)
        e.ins("movw r12, #0xffff")
        e.ins("strh.w r12, [sp, #0x34]")
        # lv_anim_start(&a)
        e.ins("mov r0, sp")
        e.ins("ldr.w r12, [r4, #0x24]")
        e.ins("blx r12")
        # state[i] = img
        e.ins("str.w r6, [r8, #%d]" % (4 * i))

    # tail-call stock update-hands helper sub_0e7d(thumb 0xe7d)
    e.add_pc("r3", SUB_0E7D)
    e.ins("blx r3")
    e.ins("add.w sp, sp, #0x5c")
    e.ins("pop.w {r4-r8, pc}")

    # align prop_deinit entry to 4 bytes with NOP padding
    while e.addr % 4:
        e.ins("nop")

    # ======================= prop_deinit =======================
    e.label("prop_deinit")
    e.ins("push.w {r4-r8, lr}")
    e.add_pc("r4", GOT_BASE)
    e.add_pc("r8", "state")
    for i in range(4):
        e.ins("ldr.w r6, [r8, #%d]" % (4 * i))
        e.branch("cbz r6, #{t:#x}", f"skip_{i}")
        e.ins("mov r0, r6")
        e.ins("movs r1, #0")
        e.ins("ldr.w r12, [r4, #0x40]")   # lv_anim_del
        e.ins("blx r12")
        e.ins("mov r0, r6")
        e.ins("ldr.w r12, [r4, #0x4c]")   # lv_obj_del
        e.ins("blx r12")
        e.ins("mov.w r7, #0")
        e.ins("str.w r7, [r8, #%d]" % (4 * i))
        e.label(f"skip_{i}")
    # return values expected by patched cleanup: r0="ex00712", r3=0x54
    e.add_pc("r0", MODNAME_VADDR)
    e.ins("movs r3, #0x54")
    e.ins("pop.w {r4-r8, pc}")

    # ---------------- layout after code ----------------
    code_len = e.addr - e.base
    p = (e.addr + 3) & ~3
    e.pool_addr = p
    nslots = len(e.slots)
    path_addr = p + 4 * nslots
    path_bytes = PROP_PATH.encode("ascii") + b"\x00"
    table_addr = (path_addr + len(path_bytes) + 3) & ~3
    table_bytes = b"".join(struct.pack("<hhII", x, y, a0, a1) for x, y, a0, a1 in PROPS)
    state_addr = table_addr + len(table_bytes)
    state_bytes = b"\x00" * 16
    end_addr = state_addr + len(state_bytes)
    e.symbols = {"path": path_addr, "table": table_addr, "state": state_addr}

    def resolve(t):
        if isinstance(t, str):
            return e.symbols[t]
        return t

    pool_vals = []
    for v in e.slots:
        if isinstance(v, tuple) and v[0] == "ADD_PC":
            _, add_addr, target = v
            tgt = resolve(target)
            val = (tgt - (add_addr + 4)) & 0xffffffff
        else:
            val = int(v) & 0xffffffff
        pool_vals.append(val)
    pool_bytes = b"".join(struct.pack("<I", v) for v in pool_vals)

    # second pass: assemble final instructions
    code = bytearray()
    for it in e.items:
        s = it["fn"](True, it["addr"])
        b = asm(s, it["addr"])
        if len(b) != it["size"]:
            raise RuntimeError(f"size changed at {it['addr']:#x}: {s!r} {it['size']} -> {len(b)}")
        code += b
    assert len(code) == code_len

    block = bytearray(code)
    block += b"\x00" * (e.pool_addr - (e.base + len(block)))
    block += pool_bytes
    block += path_bytes
    block += b"\x00" * (table_addr - (e.base + len(block)))
    block += table_bytes
    assert e.base + len(block) == state_addr
    block += state_bytes
    assert len(block) % 4 == 0
    return e, bytes(block)


def disasm_range(data, addr, n):
    return "\n".join(f"  {i.address:04x}: {i.bytes.hex():<12} {i.mnemonic} {i.op_str}"
                     for i in cs.disasm(data, addr))[:0] if False else None


def main():
    wrapped = open(SRC_WRAPPED, "rb").read()
    assert len(wrapped) == 14488, len(wrapped)
    assert struct.unpack("<I", wrapped[-4:])[0] == crc32_mpeg2(wrapped[:-4])
    raw = bytearray(wrapped[:-4])
    assert len(raw) == FILE_APPEND

    e, block = build_block()
    prop_init_addr = e.labels["prop_init"]
    prop_deinit_addr = e.labels["prop_deinit"]
    print(f"block: {len(block)} bytes @ vaddr {VADDR_BASE:#x}..{VADDR_BASE + len(block):#x}")
    print(f"prop_init={prop_init_addr:#x} prop_deinit={prop_deinit_addr:#x} "
          f"pool={e.pool_addr:#x} path={e.symbols['path']:#x} table={e.symbols['table']:#x} state={e.symbols['state']:#x}")
    print("slots:", [hex(v) if isinstance(v, int) else v for v in [s if not isinstance(s, tuple) else "ADD_PC" for s in e.slots]])

    # sanity: disassemble first part and deinit entry
    for a, n in ((prop_init_addr, 64), (prop_deinit_addr, 64)):
        idx = a - VADDR_BASE
        chunk = b"".join(it["ph"] for it in e.items)  # placeholder disasm not needed
    print("code bytes available:", len(block), "init->deinit pad:", prop_deinit_addr - (VADDR_BASE + len(block)))

    # ---- ELF patches ----
    # 1) zero p_clk_00712 BSS slot (4 bytes at vaddr 0x3700 = file 0x357c)
    bss_off = 0x357c
    assert raw[bss_off:bss_off + 4] != b"\x00\x00\x00\x00"
    raw[bss_off:bss_off + 4] = b"\x00\x00\x00\x00"

    # 2) patch cleanup (vaddr 0x1336 -> file 0x11b6): BL prop_deinit + NOP
    off_clean = 0x1336 - 0x180
    bl_del = asm(f"bl #{prop_deinit_addr:#x}", 0x1336)
    assert len(bl_del) == 4
    raw[off_clean:off_clean + 6] = bl_del + b"\x00\xbf"
    print("cleanup patch @file", hex(off_clean), raw[off_clean:off_clean + 6].hex(" "))

    # 3) patch init tail (vaddr 0x1c20 -> file 0x1aa0): BL prop_init
    off_init = 0x1c20 - 0x180
    bl_init = asm(f"bl #{prop_init_addr:#x}", 0x1c20)
    assert len(bl_init) == 4
    raw[off_init:off_init + 4] = bl_init
    print("init patch @file", hex(off_init), bl_init.hex(" "))

    # 4) append block
    assert len(raw) == FILE_APPEND
    raw += block
    new_total_ph1 = len(raw) - PH1_OFF
    # PH1 header in ELF program header table
    e_phoff = struct.unpack_from("<I", raw, 0x1c)[0]
    ph1 = e_phoff + 32
    p_type, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_flags, p_align = struct.unpack_from("<8I", raw, ph1)
    print(f"PH1 before: type={p_type} off={p_offset:#x} vaddr={p_vaddr:#x} filesz={p_filesz:#x} memsz={p_memsz:#x} flags={p_flags:#x}")
    assert p_type == 1 and p_offset == PH1_OFF and p_vaddr == VADDR_BASE_PH1
    struct.pack_into("<I", raw, ph1 + 16, new_total_ph1)   # p_filesz
    struct.pack_into("<I", raw, ph1 + 20, new_total_ph1)   # p_memsz
    print(f"PH1 after : filesz={new_total_ph1:#x} memsz={new_total_ph1:#x} raw_len={len(raw)}")
    assert len(raw) % 4 == 0
    assert p_vaddr + new_total_ph1 == VADDR_BASE + len(block)

    wrap = wrap_for_transfer(bytes(raw))
    assert len(wrap) == len(raw) + 4

    raw_path = os.path.join(OUT_DIR, "ex00712.so")
    wrap_path = os.path.join(OUT_DIR, "ex00712.so.transfer")
    open(raw_path, "wb").write(raw)
    open(wrap_path, "wb").write(wrap)
    print("wrote", raw_path, len(raw), "wrapped", len(wrap))

    # quick verification dump for human review
    print("---- prop_init disasm (first 70 insns)")
    cnt = 0
    for i in cs.disasm(bytes(block[prop_init_addr - VADDR_BASE:]), prop_init_addr):
        print(f"  {i.address:04x}: {i.bytes.hex():<16} {i.mnemonic} {i.op_str}")
        cnt += 1
        if cnt >= 62: break
    print("---- prop_deinit disasm")
    for i in cs.disasm(bytes(block[prop_deinit_addr - VADDR_BASE:]), prop_deinit_addr):
        print(f"  {i.address:04x}: {i.bytes.hex():<16} {i.mnemonic} {i.op_str}")
        if i.mnemonic == "pop": break


if __name__ == "__main__":
    main()

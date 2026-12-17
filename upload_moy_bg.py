"""
Upload a binary file to /images_fs/dynamic_bg/moy_user_bg.bin on Gelius GP-SW010
via the SiFli sifli_sd BLE watchface transfer protocol, then send the MoYoung
activation commands so the watch applies the new custom photo.

Protocol replicated from the iPhone capture and the SiFli receiver sources
(SiFli-Bluetooth: bf0_sibles_serial_trans_service.c, bf0_sibles_watchface.c;
SiFli-SDK example file_recv.c):

  Application message (watchface protocol, little-endian):
      u16 message_id, u16 data_len, data[data_len]

  Serial transport (one ATT write = one serial segment, category 0x04):
      unfragmented: 04 00 <len:u16> <message...>
      first:        04 01 <total:u16> <message[0 : max-4]>
      middle:       04 02 <message[... : max-2]>
      last:         04 03 <message[rest]>
    The watch reassembles fragments per ATT write, so a serial segment must
    never be split across ATT writes (that was the cause of error 0x0a/2).
    Segment size is derived from the negotiated ATT MTU (phone->watch value
    limit = MTU - 3; iPhone capture used MTU 247 -> 244-byte writes).

  Transfer payload = file padded with zeros to a multiple of 4 bytes
                     + CRC32/MPEG-2 (init 0xFFFFFFFF, no final xor) LE u32

  Messages:
    0x00 START(type, phone_type, all_files_len)  -> 0x01 START_RSP
    0x0d FILE_INFO(blocks, 0)                    -> 0x0e INFO_RSP
    0x02 FILE_START(file_len, name_len, name)    -> 0x03 FILE_START_RSP
    0x04 DATA(seq:u32, chunk)                    -> 0x05 DATA_RSP(status, index)
    0x06 FILE_END                                -> 0x07 FILE_END_RSP
    0x08 END                                     -> 0x09 END_RSP
  then the MoYoung FEE2 activation sequence (responses on FEE3).

Usage:
    python -u upload_moy_bg.py <file.bin>
    python -u upload_moy_bg.py --restore        (original backup from capture_analysis/)
"""
import asyncio
import struct
import sys
import time
from pathlib import Path
from bleak import BleakScanner, BleakClient

ADDRESS = "F3:09:05:07:F2:AD"
SERVICE_UUID = "00000000-0000-0000-6473-5f696c666973"
DATA_CHAR_UUID = "00000000-0000-0200-6473-5f696c666973"
PATH = b"/images_fs/dynamic_bg/moy_user_bg.bin"

MOY_CTRL_UUID = "0000fee2-0000-1000-8000-00805f9b34fb"
MOY_NOTIFY_UUID = "0000fee3-0000-1000-8000-00805f9b34fb"

SERIAL_CATE_ID = 0x04
BLOCK_SIZE = 1024     # file bytes per DATA message (capture: 1024 + 4-byte seq)
ACK_TIMEOUT = 15.0    # seconds to wait for one watch response

# Watchface protocol message IDs (bf0_sibles_watchface.h)
WF_START_REQ = 0x0000
WF_START_RSP = 0x0001
WF_FILE_START_REQ = 0x0002
WF_FILE_START_RSP = 0x0003
WF_DATA = 0x0004
WF_DATA_RSP = 0x0005
WF_END_REQ = 0x0006
WF_END_RSP = 0x0007
WF_FINISH_REQ = 0x0008
WF_FINISH_RSP = 0x0009
WF_LOSE_CHECK_REQ = 0x000A
WF_LOSE_CHECK_RSP = 0x000B
WF_FILE_INFO_REQ = 0x000D
WF_FILE_INFO_RSP = 0x000E

STATUS_NAMES = {
    0: "OK", 1: "GENERAL_ERROR", 2: "RECEIVE_ERROR (serial-reassembly failed)",
    3: "LEN_ERROR", 4: "INDEX_ERROR", 5: "STATE_ERROR", 6: "DISCONNECT",
    7: "DOWNLOAD_NOT_ONGOING", 8: "REMOTE_ABORT", 9: "REMOTE_FILE_SIZE_CHECK_ERROR",
    20: "APP_ERROR", 21: "FILE_SIZE_ALIGNED_MISSING", 22: "FILE_PATH_ERROR",
    25: "FILE_OPEN_ERROR", 29: "FILE_SIZE_ERROR", 31: "CRC_CALCULATE_ERROR",
    32: "SPACE_ERROR",
}

# MoYoung commands captured right after the custom-photo upload (FEE2 writes)
MOY_ACTIVATION = [
    "fe ea 30 05 39",
    "fe ea 30 05 29",
    "fe ea 30 05 84",
    "fe ea 30 06 b4 00",
    "fe ea 30 06 5a 08",
    "fe ea 30 06 b7 06",
    "fe ea 30 06 b4 10",
    "fe ea 30 06 b4 12",
    "fe ea 30 06 b4 20",
    "fe ea 30 07 b7 0a 03",
    "fe ea 30 07 b7 0a 0b",
    "fe ea 30 05 39",
]


# ----------------------------------------------------------------------------
# Payload preparation: 4-byte alignment + CRC32/MPEG-2
# ----------------------------------------------------------------------------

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
    """Return file padded to 4 bytes + trailing CRC32 (LE), as Da Fit sends it."""
    # The captured backup already ends with its own transfer CRC: strip it.
    if len(data) >= 8 and len(data) % 4 == 0:
        if struct.unpack("<I", data[-4:])[0] == crc32_mpeg2(data[:-4]):
            data = data[:-4]
    pad = (-len(data)) % 4
    body = data + b"\x00" * pad
    return body + struct.pack("<I", crc32_mpeg2(body))


# ----------------------------------------------------------------------------
# Watchface application messages (no transport framing)
# ----------------------------------------------------------------------------

def wf_message(msg_id: int, data: bytes = b"") -> bytes:
    return struct.pack("<HH", msg_id, len(data)) + data


def build_ctrl0(total_len: int) -> bytes:
    # type=2 (BACKGROUND_PIC), phone_type=1 (iOS), all_files_len
    return wf_message(WF_START_REQ, struct.pack("<HBI", 0x0002, 0x01, total_len))


def build_ctrl1() -> bytes:
    return wf_message(WF_FILE_INFO_REQ, struct.pack("<I", 0x00000033))


def build_ctrl_path(total_len: int, path: bytes = PATH) -> bytes:
    data = struct.pack("<IH", total_len, len(path)) + path
    return wf_message(WF_FILE_START_REQ, data)


def build_data_message(seq: int, chunk: bytes) -> bytes:
    return wf_message(WF_DATA, struct.pack("<I", seq) + chunk)


def build_ctrl_end1() -> bytes:
    return wf_message(WF_END_REQ)


def build_ctrl_end2() -> bytes:
    return wf_message(WF_FINISH_REQ)


def build_lose_check_rsp() -> bytes:
    return wf_message(WF_LOSE_CHECK_RSP)


def split_data(transfer: bytes, block_size: int = BLOCK_SIZE):
    """Yield (seq, chunk) for each DATA message; seq starts at 1."""
    seq = 1
    for off in range(0, len(transfer), block_size):
        yield seq, transfer[off:off + block_size]
        seq += 1


# ----------------------------------------------------------------------------
# SiFli serial transport: one ATT write = one serial segment
# ----------------------------------------------------------------------------

def serial_segments(message: bytes, max_value_len: int) -> list:
    """Encode one watchface message as BLE ATT write values (category 0x04).

    max_value_len is the maximum ATT value size for this connection (MTU - 3).
    Mirror of ble_serial_tran_send_data() / ble_serial_tran_set_cbk().
    """
    if max_value_len < 8:
        raise ValueError(f"ATT value limit too small: {max_value_len}")
    if len(message) + 4 <= max_value_len:
        return [bytes([SERIAL_CATE_ID, 0x00]) + struct.pack("<H", len(message)) + message]

    first_cap = max_value_len - 4
    cont_cap = max_value_len - 2
    out = []
    take = min(first_cap, len(message))
    out.append(bytes([SERIAL_CATE_ID, 0x01]) + struct.pack("<H", len(message)) + message[:take])
    pos = take
    while pos < len(message):
        rem = len(message) - pos
        if rem <= cont_cap:
            out.append(bytes([SERIAL_CATE_ID, 0x03]) + message[pos:])
            break
        out.append(bytes([SERIAL_CATE_ID, 0x02]) + message[pos:pos + cont_cap])
        pos += cont_cap
    return out


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

async def main():
    args = sys.argv[1:]
    restore_mode = "--restore" in args
    files = [a for a in args if not a.startswith("--")]

    if restore_mode:
        filepath = Path("capture_analysis/moy_user_bg.bin")
        if not filepath.exists():
            print("ERROR: backup capture_analysis/moy_user_bg.bin not found")
            return
    elif files:
        filepath = Path(files[0])
        if not filepath.exists():
            print(f"ERROR: file not found: {filepath}")
            return
    else:
        print("Usage: python -u upload_moy_bg.py <file.bin>")
        print("       python -u upload_moy_bg.py --restore")
        return

    raw_file = filepath.read_bytes()
    transfer = wrap_for_transfer(raw_file)
    if len(transfer) % 4 != 0:
        print(f"ERROR: transfer length {len(transfer)} not 4-byte aligned")
        return

    data_msgs = [(seq, build_data_message(seq, chunk)) for seq, chunk in split_data(transfer)]
    print(f"File: {filepath} ({len(raw_file)} bytes)")
    print(f"Transfer payload: {len(transfer)} bytes (4-byte padded + CRC32 "
          f"{struct.unpack('<I', transfer[-4:])[0]:#010x}), {len(data_msgs)} data block(s)")

    print(f"Scanning for {ADDRESS}...")
    device = None
    for attempt in range(1, 7):
        print(f"  scan attempt {attempt}/6 (20s)...")
        devices = await BleakScanner.discover(timeout=20.0)
        for d in devices:
            if d.address.upper() == ADDRESS.upper():
                device = d
                break
        if device:
            break
    if not device:
        print("DEVICE NOT FOUND. Is the watch awake? iPhone Bluetooth OFF?")
        return
    print(f"Found: {device.name} {device.address}")

    notif_q: asyncio.Queue = asyncio.Queue()

    def on_sifli(sender, data):
        raw = bytes(data)
        print(f"  RX {raw.hex(' ')}")
        if len(raw) >= 4 and raw[0] == SERIAL_CATE_ID and raw[1] == 0x00:
            ln = struct.unpack_from("<H", raw, 2)[0]
            payload = raw[4:4 + ln]
            if len(payload) >= 2:
                notif_q.put_nowait((struct.unpack_from("<H", payload, 0)[0], payload))

    try:
        async with BleakClient(device) as client:
            mtu = int(client.mtu_size)
            max_value = min(mtu - 3, 244) if mtu > 23 else 20
            print(f"Connected: {client.is_connected}, negotiated MTU={mtu}, "
                  f"ATT value limit={max_value}")

            data_char = client.services.get_characteristic(DATA_CHAR_UUID)
            if data_char is None:
                print("ERROR: sifli_sd data characteristic not found")
                return
            print(f"Data char: handle={data_char.handle}")

            await client.start_notify(data_char, on_sifli)
            await asyncio.sleep(0.2)

            async def send_message(message: bytes, label: str, log_full: bool = False):
                segs = serial_segments(message, max_value)
                for seg in segs:
                    if len(seg) > max_value:
                        raise RuntimeError(f"internal: segment {len(seg)} > {max_value}")
                    await client.write_gatt_char(data_char, seg, response=False)
                if log_full:
                    print(f"TX {label}: " + " | ".join(s.hex(" ") for s in segs))
                else:
                    sizes = ",".join(str(len(s)) for s in segs)
                    print(f"TX {label}: {len(segs)} segment(s) [{sizes}], "
                          f"{sum(len(s) for s in segs)} bytes, msg {message[:4].hex(' ')}...")
                return segs

            async def expect(expected_cmd: int, label: str, timeout: float = ACK_TIMEOUT):
                deadline = time.monotonic() + timeout
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError(f"timeout waiting for {label}")
                    try:
                        cmd, payload = await asyncio.wait_for(notif_q.get(), timeout=remaining)
                    except asyncio.TimeoutError:
                        raise TimeoutError(f"timeout waiting for {label}")
                    if cmd == WF_LOSE_CHECK_REQ and len(payload) >= 8:
                        reason, idx = struct.unpack_from("<HI", payload, 2)
                        if reason == 7:  # DOWNLOAD_NOT_ONGOING: answer so the watch keeps waiting
                            print(f"  <- LOSE_CHECK_REQ reason={reason} idx={idx}; replying LOSE_CHECK_RSP")
                            await send_message(build_lose_check_rsp(), "LOSE_CHECK_RSP")
                            continue
                        raise RuntimeError(
                            f"watch serial/watchface error: reason={reason} "
                            f"({STATUS_NAMES.get(reason, '?')}), index={idx}")
                    if cmd == expected_cmd:
                        status = struct.unpack_from("<H", payload, 2)[0] if len(payload) >= 4 else 0
                        extra = ""
                        if len(payload) >= 12 and cmd == WF_START_RSP:
                            max_len, ver, blk_len, blk_left = struct.unpack_from("<HHHI", payload, 4)
                            extra = (f" max_data_len={max_len} ver={ver} block_len={blk_len} "
                                     f"free/left={blk_left} ({blk_left / 1024:.0f} KiB?)")
                        if len(payload) >= 8 and cmd == WF_DATA_RSP:
                            idx = struct.unpack_from("<I", payload, 4)[0]
                            extra = f" index={idx}"
                        print(f"  <- {label}: status={status} ({STATUS_NAMES.get(status, '?')}){extra}")
                        if status != 0:
                            raise RuntimeError(f"{label} rejected by watch: status={status} "
                                               f"({STATUS_NAMES.get(status, '?')})")
                        return payload
                    print(f"  (unexpected msg 0x{cmd:04x} while waiting for {label}: "
                          f"{payload.hex(' ')})")

            # ---- handshake ----
            await send_message(build_ctrl0(len(transfer)), "START 0x00", log_full=True)
            await expect(WF_START_RSP, "START_RSP")

            await send_message(build_ctrl1(), "FILE_INFO 0x0d", log_full=True)
            await expect(WF_FILE_INFO_RSP, "INFO_RSP")

            await send_message(build_ctrl_path(len(transfer)), "FILE_START 0x02", log_full=True)
            await expect(WF_FILE_START_RSP, "FILE_START_RSP")

            # ---- data blocks: each DATA message is one reassembled serial message ----
            print(f"\nSending {len(data_msgs)} data block(s); serial segments per block:")
            sample = serial_segments(data_msgs[0][1], max_value)
            print("  block 1 segments: " + ", ".join(str(len(s)) for s in sample) +
                  f" (total {sum(len(s) for s in sample)} bytes for {len(data_msgs[0][1])}-byte message)")
            t0 = time.monotonic()
            for i, (seq, msg) in enumerate(data_msgs, 1):
                await send_message(msg, f"DATA #{i} seq={seq}", log_full=False)
                await expect(WF_DATA_RSP, f"DATA_RSP {i}/{len(data_msgs)}")
            print(f"  data phase took {time.monotonic() - t0:.2f}s")

            # ---- close file and finish ----
            await send_message(build_ctrl_end1(), "FILE_END 0x06", log_full=True)
            await expect(WF_END_RSP, "FILE_END_RSP")

            await send_message(build_ctrl_end2(), "END 0x08", log_full=True)
            await expect(WF_FINISH_RSP, "END_RSP")
            print("\nFile transfer completed and confirmed by the watch.")

            # ---- MoYoung activation (same connection, as in the capture) ----
            fee2 = client.services.get_characteristic(MOY_CTRL_UUID)
            fee3 = client.services.get_characteristic(MOY_NOTIFY_UUID)
            if fee2 is None:
                print("WARN: FEE2 control characteristic not found; activation skipped.")
            else:
                if fee3 is not None and "notify" in fee3.properties:
                    await client.start_notify(
                        fee3, lambda s, d: print(f"  MOY RX {bytes(d).hex(' ')}"))
                await asyncio.sleep(0.2)
                print("\nSending MoYoung activation sequence...")
                for hx in MOY_ACTIVATION:
                    pkt = bytes.fromhex(hx)
                    await client.write_gatt_char(fee2, pkt, response=False)
                    print(f"TX MOY {pkt.hex(' ')}")
                    await asyncio.sleep(0.105)
                await asyncio.sleep(1.5)
                print("MoYoung activation sequence sent.")

            try:
                await client.stop_notify(data_char)
            except Exception:
                pass
            print("\nDONE. The watch should now show the new background.")

    except Exception as e:
        print(f"\nUPLOAD FAILED: {type(e).__name__}: {e}")
        print("The original background is still in capture_analysis/moy_user_bg.bin;")
        print("restore with: python -u upload_moy_bg.py --restore")


if __name__ == "__main__":
    asyncio.run(main())

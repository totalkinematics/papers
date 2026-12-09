"""Record the UART3 frame layouts drawn in Figure 11 from the pinned link codec.

Reads six files from a clean git archive of the pinned commit:

  firmware/pi/dog1_pi/link.py    Python codec: constants, struct formats, crc16, SLIP
  firmware/include/link.h        C++ header: field map, packet cap
  firmware/src/link.cpp          C++ codec: the byte offsets its encoders and decoders use
  firmware/pi/dog1_pi/server.py  bridge: partial-write annulment trailer, wire seq never 0
  firmware/pi/dog1_pi/config.py  bridge: UART baud rate
  firmware/src/main.cpp          Teensy: the telemetry seq byte is its own transmit counter

and checks, failing loudly on any mismatch:

  1. the git blob id of every file equals the pinned one;
  2. the struct sizes are 34, 2 and 40 B (+2 B CRC), and the byte offset of every field,
     derived from the Python struct formats, equals the offset link.cpp encodes and decodes;
  3. crc16(b"123456789") == 0x29B1 (CRC-16/CCITT-FALSE check value);
  4. worst-case SLIP framing (every byte escaped) is 2N + 2 B: 74, 10 and 86 B;
  5. the pinned SlipDecoder drops a partially written Command, Sync or Telemetry frame
     followed by the trailer ESC 0x00 END at every split point (escaped bytes included),
     and still decodes the next whole frame;
  6. a 64-byte packet passes the decoder and a 65-byte one is discarded.

The pinned link.py is imported read-only from the archive (standard library only).
Writes figures/data/fig11_fields.csv (one row per field) and fig11_fields.json.

Usage:  python figures/src/fig11_layouts.py <clean git archive of the pinned commit>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import re
import struct
import sys
from pathlib import Path

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
OUT = Path(__file__).resolve().parents[1] / "data"

# git rev-parse PIN:<path>
BLOBS = {
    "firmware/pi/dog1_pi/link.py": "73b2c1649dd00b55e5a31a09395b1a76f3fabbc9",
    "firmware/include/link.h": "7d125efb103aba3f28e133d558f23c4c8cf07900",
    "firmware/src/link.cpp": "251cd3bc6861a58edfcc1dfc40f05551d1793a66",
    "firmware/pi/dog1_pi/server.py": "95a1838a0f971732f267fe894d224b8435e24efa",
    "firmware/pi/dog1_pi/config.py": "000d68dd115be6a1875342ae6659b0a32f860ac5",
    "firmware/src/main.cpp": "c5673248917accbc18b2ff1e4edc79c32fdb5a0d",
}

# Field order inside each struct format, with the C++ member that link.cpp reads and writes.
# kind: const (type byte), u8, bits (bit field), enum, i16, u16, array (12 x i16), crc.
# role: wire_seq (8-bit wire sequence byte), ack (acknowledgement bytes), counter, none.
FIELDS = {
    "Command": [
        ("type", "type", "const", "none"),
        ("seq", "seq", "u8", "wire_seq"),
        ("flags", "flags", "bits", "none"),
        ("gait", "gait", "enum", "none"),
        ("vx", "vx_mm_s", "i16", "none"),
        ("vy", "vy_mm_s", "i16", "none"),
        ("wz", "wz_mrad_s", "i16", "none"),
        ("joint target", "joint_mrad", "array", "none"),
    ],
    "Sync": [
        ("type", "type", "const", "none"),
        ("seq", "seq", "u8", "wire_seq"),
    ],
    "Telemetry": [
        ("type", "type", "const", "none"),
        ("seq", "seq", "u8", "counter"),
        ("mode", "mode", "enum", "none"),
        ("fault", "fault", "enum", "none"),
        ("fault node", "fault_node", "u8", "none"),
        ("gait", "gait", "enum", "none"),
        ("status", "status", "bits", "none"),
        ("roll", "roll_mrad", "i16", "none"),
        ("pitch", "pitch_mrad", "i16", "none"),
        ("range", "range_mm", "u16", "none"),
        ("joint angle", "joint_mrad", "array", "none"),
        ("ack flags", "ack_flags", "bits", "ack"),
        ("cmd ack", "cmd_ack", "u8", "ack"),
        ("sync ack", "sync_ack", "u8", "ack"),
    ],
}
UNITS = {"vx": "mm/s", "vy": "mm/s", "wz": "mrad/s", "roll": "mrad", "pitch": "mrad",
         "range": "mm", "joint target": "mrad", "joint angle": "mrad"}


def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def line_of(text: str, needle: str, after: str | None = None) -> int:
    """1-based line of the first `needle` (after the first `after`, if given)."""
    start = 0
    if after is not None:
        start = text.find(after)
        if start < 0:
            raise SystemExit("not found in pinned source: %r" % after)
    i = text.find(needle, start)
    if i < 0:
        raise SystemExit("not found in pinned source: %r" % needle)
    return text.count("\n", 0, i) + 1


def load_link(path: Path):
    spec = importlib.util.spec_from_file_location("dog1_link_pinned", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses resolve string annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


def struct_offsets(fmt: str):
    """(offset, size, code) per scalar of a little-endian struct format, in order."""
    if not fmt.startswith("<"):
        raise SystemExit("struct format is not little endian: %s" % fmt)
    out, off = [], 0
    for count, code in re.findall(r"(\d*)([BbhHiI])", fmt[1:]):
        size = struct.calcsize("<" + code)
        for _ in range(int(count or 1)):
            out.append((off, size, code))
            off += size
    return out, off


def field_rows(frame: str, fmt: str, length: int):
    scalars, total = struct_offsets(fmt)
    if total != length:
        raise SystemExit("%s: struct %s is %d B, header says %d" % (frame, fmt, total, length))
    rows, i = [], 0
    for name, member, kind, role in FIELDS[frame]:
        n = 12 if kind == "array" else 1
        group = scalars[i:i + n]
        i += n
        first = group[0][0]
        last = group[-1][0] + group[-1][1] - 1
        rows.append(dict(frame=frame, field=name, first_byte=first, last_byte=last,
                         n_bytes=last - first + 1, kind=kind, role=role,
                         struct_code=("%d%s" % (n, group[0][2])) if n > 1 else group[0][2],
                         unit=UNITS.get(name, ""), cpp_member=member))
    if i != len(scalars):
        raise SystemExit("%s: %d struct scalars left unassigned" % (frame, len(scalars) - i))
    rows.append(dict(frame=frame, field="CRC", first_byte=length, last_byte=length + 1, n_bytes=2,
                     kind="crc", role="none", struct_code="H", unit="", cpp_member="crc16"))
    return rows


def cpp_offsets(cpp: str, var: str):
    """Byte offsets link.cpp uses for each member in one encoder or decoder body."""
    found = {}
    for m in re.finditer(r"raw\[(\d+)\]\s*=\s*(?:static_cast<uint8_t>\()?%s\.(\w+)" % var, cpp):
        found.setdefault(m.group(2), set()).add(int(m.group(1)))
    for m in re.finditer(r"put[IU]16\(raw \+ (\d+)(?: \+ 2 \* i)?, %s\.(\w+)" % var, cpp):
        found.setdefault(m.group(2), set()).add(int(m.group(1)))
    for m in re.finditer(r"%s\.(\w+)(?:\[i\])? = (?:static_cast<\w+>\()?(?:p\[(\d+)\]|get[IU]16\(p \+ (\d+))"
                         % var, cpp):
        found.setdefault(m.group(1), set()).add(int(m.group(2) or m.group(3)))
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, help="clean git archive of the pinned commit")
    args = ap.parse_args(argv)
    src = {}
    for rel_path, blob in BLOBS.items():
        data = (args.export / rel_path).read_bytes()
        if git_blob(data) != blob:
            raise SystemExit("%s is not the pinned blob" % rel_path)
        src[rel_path] = data.decode("utf-8")

    L = load_link(args.export / "firmware/pi/dog1_pi/link.py")
    header, cpp = src["firmware/include/link.h"], src["firmware/src/link.cpp"]
    server, config, main_cpp = (src["firmware/pi/dog1_pi/server.py"], src["firmware/pi/dog1_pi/config.py"],
                                src["firmware/src/main.cpp"])

    # 1-2. sizes, constants shared by the twins, offsets.
    frames = {"Command": (L._COMMAND.format, L.COMMAND_LEN, L.TYPE_COMMAND, "c"),
              "Sync": (L._SYNC.format, L.SYNC_LEN, L.TYPE_SYNC, "s"),
              "Telemetry": (L._TELEMETRY.format, L.TELEMETRY_LEN, L.TYPE_TELEMETRY, "t")}
    for py, cc in (("END", "kEnd"), ("ESC", "kEsc"), ("ESC_END", "kEscEnd"), ("ESC_ESC", "kEscEsc"),
                   ("TYPE_COMMAND", "kTypeCommand"), ("TYPE_SYNC", "kTypeSync"),
                   ("TYPE_TELEMETRY", "kTypeTelemetry"), ("COMMAND_LEN", "kCommandLen"),
                   ("SYNC_LEN", "kSyncLen"), ("TELEMETRY_LEN", "kTelemetryLen"),
                   ("MAX_PACKET", "kMaxPacket"), ("FLAG_ENABLE", "kFlagEnable"),
                   ("FLAG_CLEAR_FAULT", "kFlagClearFault"), ("FLAG_RESUME", "kFlagResume"),
                   ("ACK_CMD_VALID", "kAckCmdValid"), ("ACK_SYNC_VALID", "kAckSyncValid"),
                   ("STATUS_OBSTACLE_STOP", "kStatusObstacleStop"), ("STATUS_CONTACT_FL", "kStatusContactFL"),
                   ("STATUS_SELF_TEST_OK", "kStatusSelfTestOk"), ("STATUS_BATTERY_LOW", "kStatusBatteryLow"),
                   ("STATUS_IMU_STALE", "kStatusImuStale")):
        m = re.search(r"constexpr \w+ %s = (0x[0-9A-Fa-f]+|\d+);" % cc, header)
        if not m or int(m.group(1), 0) != getattr(L, py):
            raise SystemExit("link.h %s does not match link.py %s" % (cc, py))
    if (L.END, L.ESC, L.ESC_END, L.ESC_ESC) != (0xC0, 0xDB, 0xDC, 0xDD):
        raise SystemExit("SLIP bytes changed")
    if (L.COMMAND_LEN, L.SYNC_LEN, L.TELEMETRY_LEN, L.MAX_PACKET) != (34, 2, 40, 64):
        raise SystemExit("packet sizes changed")
    if "kMaxPacket = 64;  // unframed, CRC included" not in header:
        raise SystemExit("link.h no longer documents the 64-byte cap as unframed with CRC")

    rows = []
    for frame, (fmt, length, type_byte, var) in frames.items():
        frows = field_rows(frame, fmt, length)
        enc = cpp[cpp.index("size_t encode%s(" % frame):]
        enc = enc[:enc.index("\n}\n") if "\n}\n" in enc else enc.index("\r\n}\r\n")]
        dec = cpp[cpp.index("bool decode%s(" % frame):]
        dec = dec[:dec.index("\n}\n") if "\n}\n" in dec else dec.index("\r\n}\r\n")]
        if "raw[0] = kType%s;" % frame not in enc or "p[0] != kType%s" % frame not in dec:
            raise SystemExit("%s: type byte not at offset 0 in link.cpp" % frame)
        got_enc, got_dec = cpp_offsets(enc, var), cpp_offsets(dec, var)
        for r in frows:
            if r["kind"] in ("const", "crc"):
                continue
            want = {r["first_byte"]}
            if got_enc.get(r["cpp_member"]) != want or got_dec.get(r["cpp_member"]) != want:
                raise SystemExit("%s.%s: struct offset %d, link.cpp encode %s decode %s"
                                 % (frame, r["field"], r["first_byte"], got_enc.get(r["cpp_member"]),
                                    got_dec.get(r["cpp_member"])))
        for r in frows:
            r["type_byte"] = "0x%02X" % type_byte if r["kind"] == "const" else ""
        rows += frows

    # 3. CRC check value.
    crc_check = L.crc16(b"123456789")
    if crc_check != 0x29B1:
        raise SystemExit("crc16 check value is 0x%04X" % crc_check)

    # 4. Worst-case framing: every byte of an N-byte packet (CRC included) needs an escape.
    framed = {}
    for frame, (_, length, _, _) in frames.items():
        n = length + 2
        framed[frame] = {"packet_with_crc_B": n,
                         "framed_worst_B": len(L.slip_frame(bytes([L.END]) * n)),
                         "framed_worst_B_alt": len(L.slip_frame(bytes([L.ESC]) * n))}
        if not framed[frame]["framed_worst_B"] == framed[frame]["framed_worst_B_alt"] == 2 * n + 2:
            raise SystemExit("%s: worst-case framing is not 2N + 2" % frame)
    if [framed[f]["framed_worst_B"] for f in ("Command", "Sync", "Telemetry")] != [74, 10, 86]:
        raise SystemExit("framed sizes changed: %s" % framed)

    # 5. Annulment trailer at every split point of real frames that contain escapes.
    trailer = bytes((L.ESC, 0x00, L.END))
    vx_escapes = struct.unpack("<h", bytes((L.ESC, L.END)))[0]
    samples = {
        "Command": L.Command(seq=L.END, flags=L.FLAG_ENABLE, gait=L.GaitMode.TROT, vx_mm_s=vx_escapes,
                             vy_mm_s=-120, wz_mrad_s=300, joint_mrad=tuple(range(-6, 6))).encode(),
        "Sync": L.Sync(seq=L.ESC).encode(),
        "Telemetry": L.Telemetry(seq=L.END, mode=1, status=0x22, roll_mrad=vx_escapes, range_mm=480,
                                 joint_mrad=(L.NO_READING_MRAD,) + tuple(range(11)),
                                 ack_flags=L.ACK_CMD_VALID | L.ACK_SYNC_VALID, cmd_ack=L.ESC,
                                 sync_ack=7).encode(),
    }
    annul = {}
    for frame, whole in samples.items():
        if L.ESC not in whole[1:-1]:
            raise SystemExit("%s sample has no escape" % frame)
        nxt = samples["Sync"] if frame != "Sync" else samples["Command"]
        want = L.SlipDecoder().feed(nxt)
        if len(want) != 1:
            raise SystemExit("reference frame does not decode")
        splits = range(1, len(whole))  # 1 = only the opening END was written; len-1 = all but the closing END
        for k in splits:
            got = L.SlipDecoder().feed(whole[:k] + trailer + nxt)
            if got != want:
                raise SystemExit("%s split at byte %d: decoder returned %r" % (frame, k, got))
        annul[frame] = {"framed_B": len(whole), "split_points": len(splits),
                        "splits_mid_escape": sum(1 for k in splits if whole[k - 1] == L.ESC),
                        "partial_frames_dropped": len(splits), "next_frame_decoded": len(splits)}

    # 6. Packet cap.
    filler = 0x11
    cap_ok = L.SlipDecoder().feed(bytes([L.END]) + bytes([filler]) * L.MAX_PACKET + bytes([L.END]))
    cap_over = L.SlipDecoder().feed(bytes([L.END]) + bytes([filler]) * (L.MAX_PACKET + 1) + bytes([L.END]))
    if [len(p) for p in cap_ok] != [64] or cap_over != []:
        raise SystemExit("64-byte cap check failed")

    sources = {
        "trailer": "firmware/pi/dog1_pi/server.py:%d" % line_of(server, "self.tx_buf[:] = bytes((ESC, 0x00, END))"),
        "unstarted_frames_dropped": "firmware/pi/dog1_pi/server.py:%d" % line_of(
            server, "self._clear_tx_buf()", after="self.tx_buf[:] = bytes((ESC, 0x00, END))"),
        "wire_seq_never_0": "firmware/pi/dog1_pi/server.py:%d" % line_of(server, "if seq != 0 and seq not in avoid:"),
        "telemetry_seq_counter": "firmware/src/main.cpp:%d" % line_of(main_cpp, "t.seq = gTxSeq++;"),
        "baud": "firmware/pi/dog1_pi/config.py:%d" % line_of(config, "LINK_BAUD = 460800"),
        "cap_comment": "firmware/include/link.h:%d" % line_of(header, "kMaxPacket = 64;  // unframed, CRC included"),
        "crc16": "firmware/pi/dog1_pi/link.py:%d" % line_of(src["firmware/pi/dog1_pi/link.py"], "def crc16("),
        "slip_decoder": "firmware/pi/dog1_pi/link.py:%d" % line_of(src["firmware/pi/dog1_pi/link.py"], "class SlipDecoder:"),
    }

    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["frame", "field", "first_byte", "last_byte", "n_bytes", "kind", "role", "struct_code",
            "unit", "type_byte", "cpp_member"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: r[k] for k in cols})
    csv_text = buf.getvalue()
    (OUT / "fig11_fields.csv").write_text(csv_text, encoding="utf-8", newline="")

    payload = {
        "pin": PIN,
        "files": BLOBS,
        "struct_formats": {f: v[0] for f, v in frames.items()},
        "lengths_B": {"Command": L.COMMAND_LEN, "Sync": L.SYNC_LEN, "Telemetry": L.TELEMETRY_LEN, "crc": 2},
        "slip": {"END": "0x%02X" % L.END, "ESC": "0x%02X" % L.ESC, "ESC_END": "0x%02X" % L.ESC_END,
                 "ESC_ESC": "0x%02X" % L.ESC_ESC},
        "framed": framed,
        "crc": {"name": "CRC-16/CCITT-FALSE", "poly": "0x1021", "init": "0xFFFF", "msb_first": True,
                "final_xor": "0x0000", "input": "123456789", "check": "0x%04X" % crc_check,
                "byte_order": "little endian (low byte first)"},
        "max_packet_B": L.MAX_PACKET,
        "cap_check": {"64_B_packet_decoded": True, "65_B_packet_discarded": True},
        "flags": {"enable": L.FLAG_ENABLE, "clear_fault": L.FLAG_CLEAR_FAULT, "resume": L.FLAG_RESUME},
        "gait": {g.name.lower(): int(g) for g in L.GaitMode},
        "status_bits": {"obstacle_stop": 0, "contact_FL_FR_BL_BR": [1, 2, 3, 4], "self_test_ok": 5,
                        "battery_low": 6, "imu_stale": 7},
        "ack_flags_bits": {"cmd_ack_valid": 0, "sync_ack_valid": 1},
        "baud": 460800,
        "annulment": {"trailer": "ESC 0x00 END", "bytes": trailer.hex(" ").upper(), "per_frame": annul},
        "sources": sources,
        "csv_sha256": hashlib.sha256(csv_text.encode("utf-8")).hexdigest(),
    }
    (OUT / "fig11_fields.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("fields %d; crc check 0x%04X; framed %s; annulment %s"
          % (len(rows), crc_check, [framed[f]["framed_worst_B"] for f in framed],
             {f: (a["split_points"], a["splits_mid_escape"]) for f, a in annul.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

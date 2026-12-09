"""Figure 7: UART3 binary frame byte layouts (Command, Sync, Telemetry) with
SLIP framing, the CRC-16 parameters, the 64-byte packet cap and the
partial-write annulment trailer.

Provenance. Every offset, length, constant and bit assignment drawn here is
read from figures/data/fig11_fields.csv and figures/data/fig11_fields.json.
figures/src/fig11_layouts.py records both from the dog1 sources at the pinned
commit.

Drawing. Byte cells are 22 pt wide on one shared byte grid; the two 24-byte
joint arrays are compressed to 62 pt each. Pure registered palette borders
frame the wire sequence byte u in amber and Telemetry ack bytes 37-39 in sky
blue over tktint fills (no off-palette pre-blended hexes). Panels are keyed a-e.
"""

from __future__ import annotations

import csv
import json
import math
import re

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
HAIR, TINT, PAPER = pc.HAIR, pc.TINT, pc.PAPER
STEM = "fig07_wire_frame_layouts"
FRAMES = ("Command", "Sync", "Telemetry")
FRAME_PANEL = {"Command": "a", "Sync": "b", "Telemetry": "c"}
DIRECTION = {"Command": "Pi 4 \u2192 Teensy", "Sync": "Pi 4 \u2192 Teensy", "Telemetry": "Teensy \u2192 Pi 4"}

U = 22.0
J = 62.0
X0 = 5.0
SH = 22.0
LH = 8.5
GAP = 9.0
CALLOUT_LINES = {"Command": 3, "Sync": 1, "Telemetry": 3}


def load():
    jpath, cpath = pc.DATA_DIR / "fig11_fields.json", pc.DATA_DIR / "fig11_fields.csv"
    js = json.loads(jpath.read_text(encoding="utf-8"))
    if pc.sha256(cpath) != js["csv_sha256"]:
        raise SystemExit("fig11_fields.csv does not match the sha256 recorded in fig11_fields.json")
    frames = {}
    with cpath.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            for k in ("first_byte", "last_byte", "n_bytes"):
                r[k] = int(r[k])
            frames.setdefault(r["frame"], []).append(r)
    for name in FRAMES:
        pos = 0
        for r in frames[name]:
            if r["first_byte"] != pos or r["last_byte"] - r["first_byte"] + 1 != r["n_bytes"]:
                raise SystemExit("%s fields are not contiguous at %s" % (name, r["field"]))
            pos += r["n_bytes"]
        if pos != js["lengths_B"][name] + js["lengths_B"]["crc"]:
            raise SystemExit("%s: fields cover %d B, json says %d + %d B"
                             % (name, pos, js["lengths_B"][name], js["lengths_B"]["crc"]))
    return frames, js


def field(frames, frame, name):
    rows = [r for r in frames[frame] if r["field"] == name]
    if len(rows) != 1:
        raise SystemExit("%s has no single field %r" % (frame, name))
    return rows[0]


def check_manuscript(frames, js):
    cap = " ".join(pc.caption_of(STEM).split())
    for name in FRAMES:
        m = re.search(
            r"\\texttt\{%s\} \(\\texttt\{(0x[0-9A-F]{2})\}, \\tkqty\{(\d+)\}\{\\byte\}~\$\+\$~\\tkqty\{(\d+)\}\{\\byte\} CRC, "
            r"\$(?:\{\\le\}\\,|\\le)\\tkqty\{(\d+)\}\{\\byte\}\$" % name, cap)
        if not m:
            raise SystemExit("fig07 caption entry for %s not found" % name)
        got = (m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)))
        want = (frames[name][0]["type_byte"], js["lengths_B"][name], js["lengths_B"]["crc"],
                js["framed"][name]["framed_worst_B"])
        if got != want:
            raise SystemExit("fig07 caption says %s %s, recorded %s" % (name, got, want))
    s, crc = js["slip"], js["crc"]
    acks = [r for r in frames["Telemetry"] if r["role"] == "ack"]
    needles = ["\\texttt{END~=~%s}" % s["END"], "\\texttt{ESC~=~%s}" % s["ESC"], crc["name"],
               "poly \\texttt{%s}" % crc["poly"], "init \\texttt{%s}" % crc["init"],
               "check \\texttt{%s} for \\texttt{\"%s\"}" % (crc["check"], crc["input"]),
               "\\num{%d}-byte unframed cap" % js["max_packet_B"],
               "3-byte partial-write annulment trailer (\\texttt{ESC~0x00~END})",
               "ack bytes~%d--%d framed in sky blue" % (acks[0]["first_byte"], acks[-1]["last_byte"]),
               "wire sequence byte $u$ framed in amber"]
    missing = [n for n in needles if n not in cap]
    if missing:
        raise SystemExit("fig07 caption lacks: %s" % "; ".join(missing))
    if len(js["annulment"]["bytes"].split()) != 3:
        raise SystemExit("annulment trailer is not 3 bytes")

    f = lambda fr, nm: field(frames, fr, nm)  # noqa: E731
    pc.require_in_tex(
        "\\tkqty{%d}{\\baud}" % js["baud"],
        "byte~%d packs three control flags (\\texttt{0x01} enable, \\texttt{0x02} clear fault, "
        "\\texttt{0x04} resume)" % f("Command", "flags")["first_byte"],
        "byte~%d encodes gait mode (\\num{0} stand, \\num{1} trot, \\num{2} joint)" % f("Command", "gait")["first_byte"],
        "bytes~%d\\nobreakdash--%d hold $(v_x, v_y, \\omega_z)$" % (f("Command", "vx")["first_byte"], f("Command", "wz")["last_byte"]),
        "bytes~%d\\nobreakdash--%d carry twelve \\texttt{int16} joint targets"
        % (f("Command", "joint target")["first_byte"], f("Command", "joint target")["last_byte"]),
        "byte~%d packs status bits (\\texttt{b0} obstacle stop, \\texttt{b1}\\nobreakdash--\\texttt{b4} foot contacts FL\\nobreakdash--BR, "
        "\\texttt{b5} self-test ok, \\texttt{b6} battery low, \\texttt{b7} IMU stale)" % f("Telemetry", "status")["first_byte"],
        "bytes~%d\\nobreakdash--%d hold roll and pitch" % (f("Telemetry", "roll")["first_byte"], f("Telemetry", "pitch")["last_byte"]),
        "bytes~%d\\nobreakdash--%d carry \\texttt{range\\_mm} (\\texttt{uint16}"
        % (f("Telemetry", "range")["first_byte"], f("Telemetry", "range")["last_byte"]),
        "bytes~%d\\nobreakdash--%d carry twelve \\texttt{int16} joint angles"
        % (f("Telemetry", "joint angle")["first_byte"], f("Telemetry", "joint angle")["last_byte"]),
        "bytes~%d\\nobreakdash--%d encode \\texttt{ack\\_flags} (\\texttt{b0} \\texttt{cmd\\_ack} valid, \\texttt{b1} "
        "\\texttt{sync\\_ack} valid; \\num{0} at boot)"
        % (f("Telemetry", "ack flags")["first_byte"], f("Telemetry", "sync ack")["last_byte"]),
    )
    if js["flags"] != {"enable": 1, "clear_fault": 2, "resume": 4}:
        raise SystemExit("Command flag bits changed: %s" % js["flags"])
    if js["gait"] != {"stand": 0, "trot": 1, "joint": 2}:
        raise SystemExit("gait codes changed: %s" % js["gait"])
    sb = js["status_bits"]
    if (sb["obstacle_stop"], sb["contact_FL_FR_BL_BR"], sb["self_test_ok"], sb["battery_low"],
            sb["imu_stale"]) != (0, [1, 2, 3, 4], 5, 6, 7):
        raise SystemExit("status bits changed: %s" % sb)
    if js["ack_flags_bits"] != {"cmd_ack_valid": 0, "sync_ack_valid": 1}:
        raise SystemExit("ack flag bits changed: %s" % js["ack_flags_bits"])
    for name in FRAMES:
        n = js["framed"][name]["packet_with_crc_B"]
        if js["framed"][name]["framed_worst_B"] != 2 * n + 2 or n > js["max_packet_B"]:
            raise SystemExit("%s framing arithmetic does not hold" % name)
    if not (js["cap_check"]["64_B_packet_decoded"] and js["cap_check"]["65_B_packet_discarded"]):
        raise SystemExit("64/65-byte cap check did not pass")
    for name, rec in js["annulment"]["per_frame"].items():
        if not (rec["partial_frames_dropped"] == rec["next_frame_decoded"] == rec["split_points"]):
            raise SystemExit("annulment check failed for %s" % name)


def bit_list(mapping, names):
    out = []
    for key, text in names:
        v = mapping[key]
        if v & (v - 1):
            raise SystemExit("%s is not a single bit" % key)
        out.append("bit %d %s" % (int(math.log2(v)), text))
    return " \u00b7 ".join(out)


def main():
    frames, js = load()
    check_manuscript(frames, js)

    tops, t = {}, 1.5
    for name in FRAMES:
        tops[name] = t
        t += 44.0 + LH * CALLOUT_LINES[name] + 4.25 + GAP - 2.0
    T_B = t
    end_y = T_B + 44.0 + 2 * LH + 5.0
    H_in = math.ceil((end_y + 2.0) / 72.0 * 100.0) / 100.0
    fig, ax, WP, HP = pc.schematic_figure("wide", H_in)

    def Y(off):
        return HP - off

    def offs(T):
        return dict(head=T + 8.0, rail=T + 16.5, top=T + 22.0, bot=T + 44.0,
                    l1=T + 44.0 + LH, l2=T + 44.0 + 2 * LH, l3=T + 44.0 + 3 * LH)

    def width(s, size=7.0, weight="normal", style="normal"):
        return pc.text_size_pt(fig, s, size, weight, style)[0]

    SP = pc.text_advance_pt(" ")

    def text(x, off, s, color=INK, size=7.0, ha="center", va="center", weight="normal", style="normal"):
        return pc.label(ax, x, Y(off), s, size=size, color=color, ha=ha, va=va, weight=weight, style=style)

    def rich(x, off, parts, ha="left"):
        parts = [tuple(p) + ("normal", 4.0)[len(p) - 2:] for p in parts]
        ws = [pc.text_advance_pt(s, 7.0, "normal", sty) for s, _, sty, _ in parts]
        total = sum(ws) + sum(p[3] for p in parts[:-1])
        cx = x if ha == "left" else x - total
        x_start = cx
        for (s, col, sty, gap), w in zip(parts, ws):
            text(cx, off, s, color=col, ha="left", style=sty)
            cx += w + gap
        return x_start, x_start + total

    def vline(x, off0, off1, color=SLATE, lw=0.4, z=2.6, dashes=None):
        ls = "-" if not dashes else (0, dashes)
        ax.plot([x, x], [Y(off0), Y(off1)], color=color, lw=lw, linestyle=ls, solid_capstyle="butt",
                dash_capstyle="butt", zorder=z)

    def hline(x0, x1, off, color=SLATE, lw=0.4, z=2.6, dashes=None):
        ls = "-" if not dashes else (0, dashes)
        ax.plot([x0, x1], [Y(off), Y(off)], color=color, lw=lw, linestyle=ls, solid_capstyle="butt",
                dash_capstyle="butt", zorder=z)

    def cell(x, w, top, h=SH, fill=PAPER, lw=0.5, ec=INK, ls="-", z=2):
        pc.sbox(ax, x, Y(top + h), w, h, lw=lw, ec=ec, fc=fill, ls=ls, z=z)

    def cell_lines(x, w, top, items, h=SH):
        cy = top + h / 2
        n = len(items)
        for i, item in enumerate(items):
            item = (item,) if isinstance(item, str) else tuple(item)
            s, col, sty = item + (INK, "normal")[len(item) - 1:]
            text(x + w / 2, cy + (i - (n - 1) / 2) * LH, s, color=col, style=sty)

    def bit_stripes(x, w, top):
        for k in range(1, 8):
            vline(x + k * w / 8, top, top + SH, color=SLATE, lw=0.3, z=2.5)

    def panel_head(x, off, letter, name, desc=None):
        cx = x
        if letter:
            text(cx, off, letter, size=8, weight="bold", ha="left", va="baseline")
            cx += width(letter, 8, "bold") + 4.5
        text(cx, off, name, size=7, color=INK, ha="left", va="baseline")
        if desc:
            text(cx + width(name, 7) + 4.5, off, desc, size=7, color=SLATEDEEP, ha="left", va="baseline")

    def leader(x, off0, off1, side=1):
        pc.connector(ax, [(x, Y(off0)), (x, Y(off1)), (x + side * 3.0, Y(off1))], color=SLATE, lw=0.5,
                     radius=1.5, head_end=False, z=3)

    def callout(x, o, line, parts, side=1):
        leader(x, o["bot"], o[line], side)
        return rich(x + side * 4.5, o[line], parts, ha="left" if side > 0 else "right")

    def bracket(x0, x1, off_cells_bottom, stem_to=None):
        yb = off_cells_bottom + 2.5
        pc.connector(ax, [(x0 + 1.0, Y(off_cells_bottom + 0.8)), (x0 + 1.0, Y(yb)), (x1 - 1.0, Y(yb)),
                          (x1 - 1.0, Y(off_cells_bottom + 0.8))], color=SLATE, lw=0.5, radius=0.8,
                     head_end=False, z=3)
        if stem_to is not None:
            xm = (x0 + x1) / 2
            vline(xm, yb, stem_to, color=SLATE, lw=0.5, z=3)

    # ------------------------------------------------------------- the strips
    geo = {}
    for name in FRAMES:
        o = offs(tops[name])
        x = X0
        cells = []
        for r in frames[name]:
            w = J if r["kind"] == "array" else U * r["n_bytes"]
            cells.append((r, x, w))
            x += w
        geo[name] = {r["field"]: (x_, w_) for r, x_, w_ in cells}
        lens = js["lengths_B"]
        panel_head(X0, o["head"], FRAME_PANEL[name], name,
                   "%s \u00b7 %s \u00b7 %d B + %d B CRC \u00b7 \u2264 %d B framed"
                   % (frames[name][0]["type_byte"], DIRECTION[name], lens[name], lens["crc"],
                      js["framed"][name]["framed_worst_B"]))
        highlights = []
        for r, cx, w in cells:
            kind, role, fld = r["kind"], r["role"], r["field"]
            fill = TINT if kind in ("const", "crc") or role in ("wire_seq", "ack") else PAPER
            cell(cx, w, o["top"], fill=fill)
            if role == "wire_seq":
                highlights.append((cx, w, C["amber"]))
            elif role == "ack":
                highlights.append((cx, w, C["sky"]))
            rail = str(r["first_byte"]) if r["n_bytes"] == 1 else "%d\u2013%d" % (r["first_byte"], r["last_byte"])
            text(cx + w / 2, o["rail"], rail, color=SLATE)
            if kind == "const":
                cell_lines(cx, w, o["top"], ["type", (r["type_byte"], SLATEDEEP)])
            elif fld == "seq":
                cell_lines(cx, w, o["top"], ["seq", ("u", INK, "italic")] if role == "wire_seq" else ["seq"])
            elif kind == "bits":
                bit_stripes(cx, w, o["top"])
            elif kind in ("enum", "u8"):
                cell_lines(cx, w, o["top"], {"fault node": ["fault", "node"], "cmd ack": ["cmd", "ack"],
                                             "sync ack": ["sync", "ack"]}.get(fld, [fld]))
            elif kind in ("i16", "u16"):
                nm = {"wz": "\u03c9z"}.get(fld, fld)
                unit = r["unit"] if kind == "i16" else "uint16 %s" % r["unit"]
                cell_lines(cx, w, o["top"], [nm, (unit, SLATEDEEP)])
                for k in range(1, r["n_bytes"]):
                    vline(cx + k * U, o["top"], o["top"] + 3.0)
                    vline(cx + k * U, o["bot"] - 3.0, o["bot"])
            elif kind == "array":
                n = int(r["struct_code"][:-1])
                if r["struct_code"][-1] != "h" or 2 * n != r["n_bytes"]:
                    raise SystemExit("%s is not an int16 array" % fld)
                cell_lines(cx, w, o["top"], ["%d \u00d7 %s" % (n, fld), (r["unit"], SLATEDEEP)])
                for k in range(1, n):
                    vline(cx + k * w / n, o["top"], o["top"] + 2.5)
                    vline(cx + k * w / n, o["bot"] - 2.5, o["bot"])
            elif kind == "crc":
                cy = o["top"] + SH / 2
                text(cx + w / 2, cy - LH / 2, "CRC")
                text(cx + U / 2, cy + LH / 2, "lo", color=SLATEDEEP)
                text(cx + 1.5 * U, cy + LH / 2, "hi", color=SLATEDEEP)
                vline(cx + U, cy + 1.0, o["bot"])
            else:
                raise SystemExit("no drawing rule for %s %s" % (name, fld))
        pc.sbox(ax, X0, Y(o["bot"]), x - X0, SH, lw=0.7, ec=INK, fc="none", z=3.5)
        # Pure registered palette highlight frames inset by 0.7 pt (100% TK_PALETTE hexes).
        for hx, hw, hcol in highlights:
            pc.sbox(ax, hx + 0.7, Y(o["bot"] - 0.7), hw - 1.4, SH - 1.4, lw=1.4, ec=hcol, fc="none", z=4.0)
        geo[name]["_end"] = (x, 0.0)
    if abs(geo["Telemetry"]["_end"][0] - (WP - X0)) > 0.01:
        raise SystemExit("Telemetry strip does not end at the right margin")

    def mid(frame, fld, dx=None):
        x, w = geo[frame][fld]
        return x + (w / 2 if dx is None else dx)

    # ------------------------------------------------------------- Command
    o = offs(tops["Command"])
    callout(mid("Command", "gait"), o, "l1",
            [(" \u00b7 ".join("%d %s" % (v, k) for k, v in sorted(js["gait"].items(), key=lambda kv: kv[1])),
              SLATEDEEP)])
    callout(mid("Command", "flags"), o, "l2",
            [("flags", INK), (bit_list(js["flags"], [("enable", "enable"), ("clear_fault", "clear fault"),
                                                      ("resume", "resume")]), SLATEDEEP)])
    callout(mid("Command", "seq"), o, "l3",
            [("wire sequence", SLATEDEEP, "normal", SP), ("u", SLATEDEEP, "italic", 0.3), (", 1\u2013255", SLATEDEEP)])
    crc = js["crc"]
    x_crc_end = geo["Command"]["_end"][0]
    cy = o["top"] + SH / 2
    hline(x_crc_end + 1.5, x_crc_end + 8.5, cy, color=SLATE, lw=0.5)
    xn = x_crc_end + 12.0
    text(xn, cy - 1.5 * LH, crc["name"], size=7, weight="bold", ha="left")
    text(xn, cy - 0.5 * LH, "poly %s \u00b7 init %s" % (crc["poly"], crc["init"]), color=SLATEDEEP, ha="left")
    text(xn, cy + 0.5 * LH, "check %s for \u201c%s\u201d" % (crc["check"], crc["input"]), color=SLATEDEEP, ha="left")
    text(xn, cy + 1.5 * LH, "computed over all earlier bytes", color=SLATEDEEP, ha="left")

    # ------------------------------------------------------------- Sync & SLIP
    o = offs(tops["Sync"])
    callout(mid("Sync", "type"), o, "l1", [("side-effect-free causal barrier", SLATEDEEP)])
    sl = js["slip"]
    xs = 250.0
    panel_head(xs, o["head"], None, "SLIP framing", "UART3 \u00b7 %s baud" % pc.fmt_int(js["baud"]))
    for x_end in (xs, xs + U + 80.0):
        cell(x_end, U, o["top"], fill=TINT)
        cell_lines(x_end, U, o["top"], ["END", (sl["END"], SLATEDEEP)])
    cell(xs + U, 80.0, o["top"], fill=PAPER, ec=SLATE, ls=(0, (2.0, 1.5)))
    cell_lines(xs + U, 80.0, o["top"], ["N-byte packet", ("incl. CRC, escaped", SLATEDEEP)])
    xe = 388.0
    text(xe, o["rail"], "escapes \u00b7 ESC = %s" % sl["ESC"], color=SLATE, ha="left")
    for i, (raw, sub) in enumerate(((sl["END"], sl["ESC_END"]), (sl["ESC"], sl["ESC_ESC"]))):
        top = o["top"] + i * 11.5
        yc = top + 5.25
        text(xe, yc, raw, ha="left")
        pc.connector(ax, [(xe + width(raw) + 2.5, Y(yc)), (WP - X0 - 2 * U - 2.0, Y(yc))], color=SLATE, lw=0.5,
                     head_len=3.2, head_hw=1.3)
        for k, s in enumerate(("ESC", sub)):
            cell(WP - X0 - 2 * U + k * U, U, top, h=10.5, fill=TINT)
            text(WP - X0 - 2 * U + k * U + U / 2, yc, s, color=INK if k == 0 else SLATEDEEP)
    fr = js["framed"]
    text(xs, o["l1"], "worst case 2N + 2 B: %s B" % " \u00b7 ".join(str(fr[n]["framed_worst_B"]) for n in FRAMES),
         color=SLATEDEEP, ha="left")

    # ------------------------------------------------------------- Telemetry
    o = offs(tops["Telemetry"])
    callout(mid("Telemetry", "seq"), o, "l1", [("own transmit counter", SLATEDEEP)])
    ack_x = geo["Telemetry"]["ack flags"][0] + 15.0
    callout(ack_x, o, "l1",
            [("ack flags", INK), ("%s \u00b7 0 at boot" % bit_list({k: 1 << v for k, v in js["ack_flags_bits"].items()},
                                                                    [("cmd_ack_valid", "cmd ack valid"),
                                                                     ("sync_ack_valid", "sync ack valid")]), SLATEDEEP)],
            side=-1)
    sb = js["status_bits"]
    st_x = geo["Telemetry"]["status"][0] + 4.0
    c = sb["contact_FL_FR_BL_BR"]
    line2 = "bit %d obstacle stop \u00b7 bits %d\u2013%d contact FL FR BL BR" % (sb["obstacle_stop"], c[0], c[-1])
    line3 = "bit %d self-test ok \u00b7 bit %d battery low \u00b7 bit %d IMU stale" % (sb["self_test_ok"], sb["battery_low"],
                                                                                    sb["imu_stale"])
    x0_, _ = callout(st_x, o, "l2", [("status", INK), (line2, SLATEDEEP)])
    text(x0_ + pc.text_advance_pt("status") + 4.0, o["l3"], line3, color=SLATEDEEP, ha="left")
    xa0, _ = geo["Telemetry"]["cmd ack"]
    xa1 = geo["Telemetry"]["sync ack"][0] + U
    bracket(xa0, xa1, o["bot"], stem_to=o["l2"] - 4.4)
    text((xa0 + xa1) / 2, o["l2"], "seq of last applied", color=SLATEDEEP)
    text((xa0 + xa1) / 2, o["l3"], "Command \u00b7 Sync", color=SLATEDEEP)

    # ------------------------------------------------------------- panel d: annulment
    ob = offs(T_B)
    panel_head(X0, ob["head"], "d", "Partial-write annulment")
    x = X0
    for items, fill, is_seq in ((["END", (sl["END"], SLATEDEEP)], TINT, False),
                                (["type", ("0x01", SLATEDEEP)], TINT, False),
                                (["seq", ("u", INK, "italic")], TINT, True),
                                (None, PAPER, False)):
        cell(x, U, ob["top"], fill=fill)
        if is_seq:
            pc.sbox(ax, x + 0.7, Y(ob["bot"] - 0.7), U - 1.4, SH - 1.4, lw=1.4, ec=C["amber"], fc="none", z=4.0)
        if items:
            cell_lines(x, U, ob["top"], items)
        else:
            bit_stripes(x, U, ob["top"])
        x += U
    hline(x, x + U, ob["top"], color=SLATE, lw=0.5, dashes=(1.2, 1.2))
    hline(x, x + U, ob["bot"], color=SLATE, lw=0.5, dashes=(1.2, 1.2))
    text(x + U / 2, ob["top"] + SH / 2, "\u2026")
    x_partial_end = x + U
    x_reset = x_partial_end + 6.0
    vline(x_reset, ob["top"] - 1.0, ob["bot"] + 2.5, color=C["vermilion"], lw=0.9, z=4, dashes=(4.0, 2.0))
    text(x_reset, ob["rail"], "link reset", color=SLATEDEEP)
    xt = x_reset + 8.0
    trailer = js["annulment"]["bytes"].split()
    if trailer != [sl["ESC"][2:], "00", sl["END"][2:]]:
        raise SystemExit("annulment trailer is not ESC 0x00 END")
    for k, items in enumerate((["ESC", (sl["ESC"], SLATEDEEP)], ["0x00"], ["END", (sl["END"], SLATEDEEP)])):
        cell(xt + k * U, U, ob["top"], fill=TINT)
        cell_lines(xt + k * U, U, ob["top"], items)
    pc.sbox(ax, xt, Y(ob["bot"]), 3 * U, SH, lw=1.0, ec=INK, fc="none", z=3.6)
    bracket(X0, x_partial_end, ob["bot"])
    text((X0 + x_partial_end) / 2, ob["l1"], "partially written frame", color=SLATEDEEP)
    bracket(xt, xt + 3 * U, ob["bot"])
    text(xt + 1.5 * U, ob["l1"], "%d-byte trailer" % len(trailer), color=SLATEDEEP)
    xo = xt + 3 * U + 10.0
    cy = ob["top"] + SH / 2
    for i, s in enumerate(("ESC 0x00 is an invalid escape,", "so the decoder drops the", "partial frame at END")):
        text(xo, cy + (i - 1) * LH, s, color=SLATEDEEP, ha="left")

    # ------------------------------------------------------------- panel e: packet cap
    xc = 330.0
    cap = js["max_packet_B"]
    panel_head(xc, ob["head"], "e", "%d-byte packet cap" % cap)
    k_b = 1.35
    xb = 368.0
    for i, name in enumerate(FRAMES):
        n = fr[name]["packet_with_crc_B"]
        yc = cy + (i - 1) * 9.0
        text(xb - 4.0, yc, name, ha="right")
        pc.sbox(ax, xb, Y(yc + 3.0), n * k_b, 6.0, lw=0.5, ec=SLATEDEEP, fc=HAIR, z=2.2)
        text(xb + n * k_b + 2.5, yc, "%d B" % n, ha="left")
    vline(xb, cy - 12.5, cy + 12.5, color=SLATEDEEP, lw=0.6, z=2.4)
    x_cap = xb + cap * k_b
    vline(x_cap, cy - 12.5, cy + 13.5, color=C["vermilion"], lw=0.9, z=4, dashes=(4.0, 2.0))
    text(x_cap, ob["rail"], "%d B" % cap, color=SLATEDEEP)
    text(xc, ob["l1"], "unframed, CRC included;", color=SLATEDEEP, ha="left")
    text(xc, ob["l2"], "a %dth byte discards the frame" % (cap + 1), color=SLATEDEEP, ha="left")

    pc.save(fig, STEM, sidecar={
        "kind": "schematic: byte layouts recorded from the pinned sources",
        "data": ["figures/data/fig11_fields.csv", "figures/data/fig11_fields.json"],
        "recorder": "figures/src/fig11_layouts.py",
        "csv_sha256": js["csv_sha256"],
        "pinned_blobs": js["files"],
        "checks": {
            "caption_numbers": "type bytes, payload and CRC lengths, worst-case framed lengths, END/ESC, "
                               "CRC poly/init/check, 64-byte cap, ESC 0x00 END trailer, bytes 37-39",
            "body_numbers": "baud, flag bits, gait codes, status bits, ack flag bits and every byte range "
                            "quoted in sections/09_appendix.tex",
            "codec": {"crc_check": crc["check"], "framed_worst_B": {n: fr[n]["framed_worst_B"] for n in FRAMES},
                      "cap": js["cap_check"], "annulment_split_points": js["annulment"]["per_frame"]},
        },
        "encoding": {"amber_frame": "wire sequence byte u of Command and Sync (byte 1; pure tkamber)",
                     "sky_frame": "Telemetry acknowledgement bytes 37-39 (pure tksky)",
                     "vermilion_dash": "link reset boundary and 64-byte packet cap (pure tkvermilion)",
                     "neutral Telemetry seq": "Teensy transmit counter (%s)" % js["sources"]["telemetry_seq_counter"]},
        "sources": js["sources"],
    })
    print("wrote %s (%.2f x %.2f in)" % (STEM, WP / 72.0, HP / 72.0))


if __name__ == "__main__":
    main()

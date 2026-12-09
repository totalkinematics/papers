"""Figure 1: layered architecture and build-target membership of the hand1
RP2040 C++17 firmware.

Data (no hand-entered numbers except the cited anchors below):
  data/fw_inventory.json  line counts, include closures and target membership
                          of every file under firmware/ at dc9dab3 (identical at
                          336cc74 and ab2f52f), plus the UF2 size row of the
                          firmware-app R32 Seat A council report.
Code anchors (dc9dab3): controller.cpp:121-137 (LineReader::feed),
  :178-210 (Controller::tick), :212-421 (Controller::handle);
  serial_tx.hpp:54-122 (ReplyTx send_line/pump), :155-168 (serve_line);
  controller.h:36-46 (Output); firmware.ino:24-43 (PcaOutput), :59-62 (Wire at
  I2C_HZ), :76-108 (loop); config.h:15 (I2C_HZ 400000);
  tests/firmware_replay.cpp:13-32 (Fake); app/client.py (SerialLink).
"""

import _common as C

STEM = "fig01_fw_architecture"

FILES = (  # (group, path) in display order
    ("core", "firmware/src/controller.h"), ("core", "firmware/src/controller.cpp"),
    ("core", "firmware/src/kinematics.h"), ("core", "firmware/src/kinematics.cpp"),
    ("core", "firmware/src/calibration.hpp"), ("core", "firmware/src/serial_tx.hpp"),
    ("core", "firmware/src/pca9685_regs.h"),
    ("device", "firmware/firmware.ino"), ("device", "firmware/src/pca9685.h"),
    ("device", "firmware/src/pca9685.cpp"),
    ("generated", "firmware/config.h"),
    ("host", "firmware/gen_config.py"),
)
GROUP_TITLE = {
    "core": "Portable core", "device": "RP2040 adapters",
    "generated": "Generated header", "host": "Generator (host Python)",
}
TARGETS = (("uf2", "UF2"), ("unit", "Unit"), ("replay", "Replay"), ("audit", "Audit"))
OUTPUT_METHODS = ("set_pulse", "all_off", "enable_outputs", "save_calibration",
                  "board_setup", "board_check", "rail_volts")  # controller.h:36-46


def build():
    inv = C.load_json("fw_inventory.json")
    lines, targets = inv["lines"], inv["targets"]
    assert set(lines) == {p for _, p in FILES} and len(lines) == 12
    assert sum(lines.values()) == inv["total_lines"] == 1702
    hand = sum(lines[p] for g, p in FILES if g in ("core", "device"))
    assert hand == 1182 and lines["firmware/config.h"] == 79
    assert lines["firmware/gen_config.py"] == 441
    uf2 = inv["uf2_sizes_council"]
    assert (uf2["flash_B"], uf2["sram_B"], uf2["warnings"]) == (68540, 15736, 0)
    assert all(inv["firmware_identical_at"].values())

    fig, ax, W, H = C.canvas("wide", 4.3)
    # 1.5 pt trim margin: the left column starts at x = 0, so shift the drawing
    # right; the right column keeps >= 2 pt of white (its last mark is at W - 4).
    ax.set_xlim(-1.5, W - 1.5)

    def Y(yt):
        return H - yt

    def rbox(x, yt, w, h, role, **kw):
        return C.role_box(ax, x, Y(yt + h), w, h, role, **kw)

    # ------------------------------------------------------------------ left
    C.label(ax, 0, Y(9), "a", size=8, weight="bold", ha="left")
    # arrow key: ink = bytes on a link, slate = function calls
    kx = 180.0
    for i, (txt, col, lw) in enumerate((("bytes", C.INK, C.LW_FLOW),
                                         ("calls", C.SLATE, C.LW_CALL))):
        x0 = kx + 50.0 * i
        C.route(ax, [(x0, Y(9)), (x0 + 16.0, Y(9))], color=col, lw=lw)
        C.label(ax, x0 + 19.0, Y(9), txt, size=7, color=C.SLATEDEEP, ha="left")

    cols = {"host": (0.0, 62.0), "device": (76.0, 150.0), "core": (164.0, 276.0)}
    heads = {"host": "Host computer", "device": "RP2040 adapters",
             "core": "Portable C++17 core"}
    for key, (x0, x1) in cols.items():
        tw = C.text_width(heads[key], 7, "bold")
        sx = (x0 + x1) / 2 - (tw + 9) / 2
        C.role_box(ax, sx, Y(26.5), 6, 6, key, r=1.2)
        C.label(ax, sx + 9, Y(23.5), heads[key], size=7, weight="bold", ha="left")

    hx0, hx1 = cols["host"]
    dx0, dx1 = cols["device"]
    kx0, kx1 = cols["core"]
    kcx, dcx = (kx0 + kx1) / 2, (dx0 + dx1) / 2
    bh = 21.0
    rows = {"feed": 34.0, "serve": 64.0, "handle": 94.0, "reply": 124.0, "tick": 158.0}
    core_txt = {
        "feed": ("LineReader::feed", "controller.cpp:121-137"),
        "serve": ("serve_line", "serial_tx.hpp:155-168"),
        "handle": ("Controller::handle", "controller.cpp:212-421"),
        "reply": ("ReplyTx  send_line, pump", "serial_tx.hpp:54-122"),
        "tick": ("Controller::tick", "controller.cpp:178-210"),
    }
    for key, yt in rows.items():
        rbox(kx0, yt, kx1 - kx0, bh, "core")
        C.two_line(ax, kcx, Y(yt + bh / 2), *core_txt[key])
    dev_txt = {
        "feed": ("USB CDC RX", "Serial, TinyUSB"),
        "reply": ("USB CDC TX", "availableForWrite()"),
        "tick": ("loop(), 10 ms tick", "firmware.ino:76-108"),
    }
    for key, (a, b) in dev_txt.items():
        yt = rows[key]
        rbox(dx0, yt, dx1 - dx0, bh, "device")
        C.two_line(ax, dcx, Y(yt + bh / 2), a, b)
    # host endpoint spans the RX..TX rows
    top, bot = rows["feed"], rows["reply"] + bh
    rbox(hx0, top, hx1 - hx0, bot - top, "host")
    hcx = (hx0 + hx1) / 2
    C.label(ax, hcx, Y((top + bot) / 2) + 9, "app/client.py", size=7.5)
    C.label(ax, hcx, Y((top + bot) / 2), "SerialLink", size=7, color=C.SLATEDEEP)
    C.label(ax, hcx, Y((top + bot) / 2) - 9,
            "%s lines" % C.fmt_int(inv["host_lines"]["app/client.py"]), size=7,
            color=C.SLATEDEEP)

    # data path: command line in, reply line out
    yin, yout = Y(rows["feed"] + bh / 2), Y(rows["reply"] + bh / 2)
    C.route(ax, [(hx1, yin), (dx0, yin)])
    C.route(ax, [(dx1, yin), (kx0, yin)])
    for a, b in (("feed", "serve"), ("serve", "handle"), ("handle", "reply")):
        C.route(ax, [(kcx, Y(rows[a] + bh)), (kcx, Y(rows[b]))])
    C.route(ax, [(kx0, yout), (dx1, yout)])
    C.route(ax, [(dx0, yout), (hx1, yout)])
    ytick = Y(rows["tick"] + bh / 2)
    C.route(ax, [(dx1, ytick), (kx0, ytick)], color=C.SLATE, lw=C.LW_CALL)

    # the Output seam (controller.h:36-46)
    st, sh = 191.0, 36.0
    C.box(ax, 0, Y(st + sh), kx1, sh, fc=C.ROLE["core"][0], ec=C.GREEN, ls=(0, (3.0, 1.6)))
    C.label(ax, 6, Y(st + 9.0), "Output  (abstract interface)", size=7.5, weight="bold",
            ha="left")
    C.label(ax, kx1 - 6, Y(st + 9.0), "controller.h:36-46, the only hardware seam", size=7,
            color=C.SLATEDEEP, ha="right")
    dot = " \u00b7 "
    C.label(ax, 6, Y(st + 19.5), dot.join(OUTPUT_METHODS[:4]), size=7, ha="left")
    C.label(ax, 6, Y(st + 28.5), dot.join(OUTPUT_METHODS[4:]), size=7, ha="left")
    # tick -> seam; handle -> seam along the gutter
    C.route(ax, [(kcx, Y(rows["tick"] + bh)), (kcx, Y(st))], color=C.SLATE,
            lw=C.LW_CALL)
    yh = Y(rows["handle"] + bh / 2)
    C.route(ax, [(kx1, yh), (kx1 + 7, yh), (kx1 + 7, Y(st + sh / 2)), (kx1, Y(st + sh / 2))],
            color=C.SLATE, lw=C.LW_CALL, r=3.0)

    # implementations below the seam
    it, ih = 240.0, 31.0
    impl = (
        ("host", 0.0, 96.0, "Fake  (host replay)", "firmware_replay.cpp:13-32",
         "records all 18 pulse widths"),
        ("device", 104.0, 200.0, "PcaOutput", "firmware.ino:24-43",
         "Wire, EEPROM, GP6, GP26"),
        ("device", 208.0, 276.0, "pca9685.{h,cpp}", "PWM driver",
         "I\u00b2C0 at 400 kHz"),
    )
    for role, x0, x1, a, b, c in impl:
        rbox(x0, it, x1 - x0, ih, role)
        cx = (x0 + x1) / 2
        for s, size in ((a, 7.5), (b, 7.0), (c, 7.0)):
            assert C.text_width(s, size) <= (x1 - x0) - 7.0, s
        C.label(ax, cx, Y(it + 6.6), a, size=7.5)
        C.label(ax, cx, Y(it + 15.6), b, size=7, color=C.SLATEDEEP)
        C.label(ax, cx, Y(it + 24.4), c, size=7, color=C.SLATEDEEP)
    for x0, x1 in ((0.0, 96.0), (104.0, 200.0)):  # realisation arrows (UML)
        cx = (x0 + x1) / 2
        C.route(ax, [(cx, Y(it)), (cx, Y(st + sh))], color=C.SLATEDEEP, lw=C.LW_BOX,
                ls=(0, (2.4, 1.6)), hollow=True, head_len=4.6, head_w=2.4)
        C.label(ax, cx + 4.0, Y(st + sh + 6.5), "implements", size=7, color=C.SLATEDEEP,
                ha="left")
    yi = Y(it + ih / 2)
    C.route(ax, [(200.0, yi), (208.0, yi)], color=C.SLATE, lw=C.LW_CALL, head_len=3.6,
            head_w=1.6)
    # target chips: drawn hollow, as the board has never been built
    ht = it + ih + 12.0
    chip = "PCA9685 \u00d7 2  (0x40, 0x41)"
    cw = C.text_width(chip, 7) + 12.0
    C.box(ax, kx1 - cw, Y(ht + 13.0), cw, 13.0, fc=C.WHITE, ec=C.SLATE, ls=(0, (1.6, 1.4)))
    C.label(ax, kx1 - cw / 2, Y(ht + 6.5), chip, size=7)
    C.route(ax, [(242.0, Y(it + ih)), (242.0, Y(ht))])
    C.honesty_note(ax, 2.6, Y(ht + 13.0) - 4.6,
                   "Cross-compiled and host-tested only;\nno board has been flashed.",
                   va="bottom")

    # ----------------------------------------------------------------- right
    rx0 = 292.0
    C.label(ax, rx0, Y(9), "b", size=8, weight="bold", ha="left")
    fx0, fw = rx0, 76.0
    pitch, fh = 13.0, 11.0
    col_x = [W - 13.0 - 25.0 * (3 - i) for i in range(4)]
    for (_, name), cx in zip(TARGETS, col_x):
        C.label(ax, cx, Y(23.5), name, size=7, weight="bold")
    scale = (fw - 2.0) / max(lines.values())
    yt = 31.0
    last = None
    for group, path in FILES:
        if group != last:
            n = sum(lines[p] for g, p in FILES if g == group)
            k = sum(1 for g, _ in FILES if g == group)
            sub = ("%d files, %s lines" % (k, C.fmt_int(n))) if k > 1 else ""
            C.label(ax, fx0, Y(yt + 5.0), GROUP_TITLE[group], size=7, weight="bold",
                    ha="left")
            if sub:
                C.label(ax, fx0 + C.text_width(GROUP_TITLE[group], 7, "bold") + 4.0,
                        Y(yt + 5.0), sub, size=7, color=C.SLATEDEEP, ha="left")
            yt += 10.0
            last = group
        n = lines[path]
        name = path.split("/")[-1]
        ec = C.ROLE[group][1]
        # the box is the full 441-line scale; the tinted bar inside is this file
        C.box(ax, fx0, Y(yt + fh), fw, fh, fc=C.WHITE, ec=ec, r=2.0)
        ax.add_patch(C.Rectangle((fx0 + 1.0, Y(yt + fh) + 1.0), n * scale, fh - 2.0,
                                 facecolor=C.tint(ec, 0.30), edgecolor="none", zorder=2.5))
        C.label(ax, fx0 + 4.0, Y(yt + fh / 2), name, size=7, ha="left")
        C.label(ax, fx0 + fw - 4.0, Y(yt + fh / 2), C.fmt_int(n), size=7,
                color=C.SLATEDEEP, ha="right")
        cy = Y(yt + fh / 2)
        if path.endswith("gen_config.py"):
            C.label(ax, (col_x[0] + col_x[-1]) / 2, cy, "host tool; --check", size=7,
                    color=C.SLATEDEEP)
        else:
            for (key, _), cx in zip(TARGETS, col_x):
                if path in targets[key]:
                    ax.plot([cx], [cy], marker="o", ms=4.2, mew=0, color=C.INK, zorder=4)
                else:
                    ax.plot([cx], [cy], marker="o", ms=3.4, mfc="none", mew=0.6,
                            color=C.SLATE, zorder=4)
        yt += pitch
    yt += 4.0
    foot = (
        "UF2 \u00b7 %s B flash \u00b7 %s B SRAM \u00b7 %d warnings"
        % (C.fmt_int(uf2["flash_B"]), C.fmt_int(uf2["sram_B"]), uf2["warnings"]),
        "Unit adds firmware_host_test.cpp (%s lines)"
        % C.fmt_int(inv["host_lines"]["tests/firmware_host_test.cpp"]),
        "Replay adds firmware_replay.cpp (%s lines)"
        % C.fmt_int(inv["host_lines"]["tests/firmware_replay.cpp"]),
        "Audit compiles pca9685.cpp against TwoWire stubs",
        "%s hand-written + %d generated + %d generator"
        % (C.fmt_int(hand), lines["firmware/config.h"], lines["firmware/gen_config.py"]),
    )
    for i, s in enumerate(foot):
        C.label(ax, fx0, Y(yt + 4.0 + 8.6 * i), s, size=7,
                color=C.INK if i == 0 else C.SLATEDEEP, ha="left")
    # membership key
    ky = Y(yt + 4.0 + 8.6 * len(foot) + 6.0)
    ax.plot([fx0 + 3.0], [ky], marker="o", ms=4.2, mew=0, color=C.INK, zorder=4)
    C.label(ax, fx0 + 8.0, ky, "compiled in that target", size=7, color=C.SLATEDEEP,
            ha="left")
    k2 = fx0 + 8.0 + C.text_width("compiled in that target", 7) + 12.0
    ax.plot([k2], [ky], marker="o", ms=3.4, mfc="none", mew=0.6, color=C.SLATE, zorder=4)
    C.label(ax, k2 + 5.0, ky, "not compiled", size=7, color=C.SLATEDEEP, ha="left")
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)

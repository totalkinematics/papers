"""Figure 4: hexapod electrical pre-flight matrix, naive vs recommended design.

Every cell is a finding returned by ``preflight()`` in
``builds/hexapods/tools/hexapod_sim.py`` at 177f532, run here on
``DESIGNS["naive"]()`` and ``DESIGNS["recommended"]()``. Rows are the 21 check
families of the appendix multiplicity table (8 per-rail servo/wire checks,
3 per-rail conditional checks, 8 global power and battery checks, 2 MCU GPIO
checks); a dash means the family emitted no finding for that design or rail.
The script asserts the paper's totals: naive 10 FAIL / 5 WARN / 5 PASS = 20,
recommended 0 FAIL / 2 WARN / 31 PASS = 33.

Model output (MO) of a static electrical budget, not measurements; no hardware
was bought, wired or powered.
"""
from __future__ import annotations

from collections import Counter, defaultdict

import _common as C
from _pinned import PIN, load_module, repo_rel

STEM = "fig04_preflight_matrix"
HEX_TOOL = "builds/hexapods/tools/hexapod_sim.py"

# The four multiplicity classes of the appendix table (sections/09_appendix.tex).
BANDS = (
    ("per-rail loop: servo and wire", ("rail.voltage", "rail.standing", "rail.continuous",
                                       "rail.burst", "rail.startup", "rail.all_stall",
                                       "wire.drop", "wire.ampacity")),
    ("per-rail loop: conditional", ("logic.voltage", "rail.input_voltage", "logic.isolation")),
    ("global: power, battery and logic supply", ("power.coverage", "battery.c_rating",
                                                 "battery.headroom", "battery.runtime",
                                                 "main.ampacity", "main.drop", "main.fuse",
                                                 "logic.rail")),
    ("MCU GPIO", ("gpio.pin", "gpio.total")),
)
PER_RAIL = set(BANDS[0][1]) | set(BANDS[1][1])
RAILS = {"naive": ("servo_all",), "recommended": ("servo_left", "servo_right", "logic_5v")}


def compute():
    hx = load_module(HEX_TOOL, "hexapod_sim_%s" % PIN)
    families = [f for _, fams in BANDS for f in fams]
    assert len(families) == len(set(families)) == 21
    assert [len(f) for _, f in BANDS] == [8, 3, 8, 2]
    out = {}
    for name in ("naive", "recommended"):
        design = hx.DESIGNS[name]()
        report = hx.preflight(design)
        cells = defaultdict(list)
        for f in report.findings:
            assert f.check in families, f.check
            if f.check in PER_RAIL:
                assert f.subject in RAILS[name], (f.check, f.subject)
                cells[(f.check, f.subject)].append(f.severity)
            else:
                cells[(f.check, None)].append((f.severity, f.subject))
        tally = Counter(f.severity for f in report.findings)
        out[name] = {"cells": dict(cells), "tally": dict(tally), "n": len(report.findings),
                     "rails": [r.name for r in design.rails],
                     "emitted_families": sorted({f.check for f in report.findings})}
        assert tuple(out[name]["rails"]) == RAILS[name], out[name]["rails"]
    assert out["naive"]["tally"] == {"FAIL": 10, "WARN": 5, "PASS": 5} and out["naive"]["n"] == 20
    assert out["recommended"]["tally"] == {"WARN": 2, "PASS": 31} and out["recommended"]["n"] == 33
    for name in out:
        for key, sev in out[name]["cells"].items():
            if key[1] is not None:
                assert len(sev) == 1, (name, key, sev)
    # logic.rail fires only when no rail feeds logic: absent from both designs.
    assert ("logic.rail", None) not in out["naive"]["cells"]
    assert ("logic.rail", None) not in out["recommended"]["cells"]
    return out


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
SEV_STYLE = {
    "FAIL": (C.data_fill("vermilion_mid"), "head"),
    "WARN": (C.data_fill("vermilion_light"), "head"),
    "PASS": (C.data_fill("neutral_light"), "body"),
}


def _cell(ax, x, y, w, h, text, sev):
    if sev is None:
        C.cell(ax, x, y, w, h, "—", "note")
        return
    fill, st = SEV_STYLE[sev]
    C.cell(ax, x, y, w, h, text, st, fill=fill)


def _global_text(fam, items):
    """Global and GPIO families: one cell; gpio.pin lists the pins it checked."""
    if not items:
        return None, None
    sevs = {s for s, _ in items}
    assert len(sevs) == 1, (fam, items)
    sev = sevs.pop()
    if fam == "gpio.pin":
        pins = ", ".join(subj.split(" ")[0] for _, subj in items)
        if len(items) == 1:
            return sev, "%s (%s)" % (sev, pins)
        return sev, "%s ×%d (%s)" % (sev, len(items), pins)
    assert len(items) == 1, (fam, items)
    return sev, sev


NAIVE_SUB = "1 shared rail: servos + logic"
REC_SUB = "2 servo rails + 1 isolated logic rail"
TOTALS_LEGEND = "FAIL / WARN / PASS"


def draw(d, H):
    W = 4.6
    fig, ax = C.diagram("text", H)
    cap7 = C.CAP * 7 * C.PT
    left, right = 0.05, W - 0.05

    # the first column holds the family names and the totals legend; size it from both
    fam_w = max(max(C.measure(fig, f, "ink") for _, fams in BANDS for f in fams),
                C.measure(fig, TOTALS_LEGEND, "note")) + 0.12
    x_naive = left + fam_w
    sub_w, sub_gap, col_gap = 0.68, 0.035, 0.10
    rec_w = 3 * sub_w + 2 * sub_gap
    x_rec = right - rec_w
    naive_w = x_rec - col_gap - x_naive
    x_sub = [x_rec + k * (sub_w + sub_gap) for k in range(3)]
    # each design's topology line must sit within the hairline drawn under it
    for sub, w in ((NAIVE_SUB, naive_w), (REC_SUB, rec_w)):
        if C.measure(fig, sub, "note") > w:
            raise ValueError("%r wider than its column (%.3f in)" % (sub, w))

    # column headers: design, topology, hairline, rail names
    y = H - 0.075 - cap7
    C.put(ax, x_naive + naive_w / 2.0, y, "naive_design", "head", ha="center")
    C.put(ax, x_rec + rec_w / 2.0, y, "recommended_design", "head", ha="center")
    y -= 9.0 * C.PT
    C.put(ax, x_naive + naive_w / 2.0, y, NAIVE_SUB, "note", ha="center")
    C.put(ax, x_rec + rec_w / 2.0, y, REC_SUB, "note", ha="center")
    y -= 0.05
    C.line(ax, [(x_naive, y), (x_naive + naive_w, y)], color=C.HAIR)
    C.line(ax, [(x_rec, y), (right, y)], color=C.HAIR)
    y -= 0.045 + cap7
    C.put(ax, left, y, "check family", "head")
    C.put(ax, x_naive + naive_w / 2.0, y, "servo_all", "body", ha="center")
    for k, rail in enumerate(RAILS["recommended"]):
        C.put(ax, x_sub[k] + sub_w / 2.0, y, rail, "body", ha="center")
    y -= 0.045

    pitch, ch = 0.118, 0.100
    band_h = 0.150
    nv, rv = d["naive"]["cells"], d["recommended"]["cells"]
    for band, fams in BANDS:
        # band header: class name and family count over a grid-tone rule
        C.line(ax, [(left, y - 0.012), (right, y - 0.012)], color=C.GRID, lw=0.6)
        C.put_runs(ax, left, y - band_h + 0.035,
                   [(band, "head"),
                    ("  %d %s" % (len(fams), "families" if len(fams) > 1 else "family"), "note")])
        y -= band_h
        for fam in fams:
            y0 = y - pitch + (pitch - ch) / 2.0
            C.put(ax, left, y0 + ch / 2.0 - cap7 / 2.0, fam, "ink")
            if fam in PER_RAIL:
                sev = nv.get((fam, "servo_all"), [None])[0]
                _cell(ax, x_naive, y0, naive_w, ch, sev, sev)
                for k, rail in enumerate(RAILS["recommended"]):
                    sev = rv.get((fam, rail), [None])[0]
                    _cell(ax, x_sub[k], y0, sub_w, ch, sev, sev)
            else:
                sev, text = _global_text(fam, nv.get((fam, None), []))
                _cell(ax, x_naive, y0, naive_w, ch, text, sev)
                sev, text = _global_text(fam, rv.get((fam, None), []))
                _cell(ax, x_rec, y0, rec_w, ch, text, sev)
            y -= pitch

    # totals
    y -= 0.045
    C.line(ax, [(left, y), (right, y)], color=C.SLATEDEEP, lw=0.6)
    y -= 0.04
    tot_h = 0.30
    y0 = y - tot_h
    lab = [("findings", "head"), (TOTALS_LEGEND, "note")]
    C.text_block(ax, left, y0 + tot_h / 2.0 + C.block_height(lab) / 2.0, lab)
    for name, x, w in (("naive", x_naive, naive_w), ("recommended", x_rec, rec_w)):
        t = d[name]["tally"]
        lines = [("%d" % d[name]["n"], "labelb"),
                 ("%d / %d / %d" % (t.get("FAIL", 0), t.get("WARN", 0), t.get("PASS", 0)), "ink")]
        C.region(ax, x, y0, w, tot_h, fill=C.TINT, r=0.02, zorder=1.0)
        C.text_block(ax, x + w / 2.0, y0 + tot_h / 2.0 + C.block_height(lines) / 2.0, lines,
                     ha="center")
    y = y0 - 0.10

    notes = [
        [("—", "note"), ("  no finding emitted. Totals differ from 21 because per-rail checks run once"
                         " per rail,", "body")],
        [("gpio.pin once per pin, and conditional checks (logic.*, rail.input_voltage) only where"
          " they apply.", "body")],
        [("Model output (MO) of preflight() at %s, not measurements; no hardware built." % PIN,
          "honest")],
    ]
    for ln in notes:
        if C.line_width(fig, ln) > right - left:
            raise ValueError("note too wide (%.3f in): %r" % (C.line_width(fig, ln), ln))
    C.text_block(ax, left, y, notes)
    bottom = y - C.block_height(notes) - C.DESC * 7 * C.PT
    return fig, bottom


def build():
    d = compute()
    fig, bottom = C.fit_height(lambda h: draw(d, h), 5.0)
    C.save(fig, STEM)
    return {
        "stem": STEM,
        "width": "text",
        "bottom_clearance_in": round(bottom, 3),
        "sources": [repo_rel(HEX_TOOL), "sections/05_guarded_physical_models_and_firmware.tex",
                    "sections/09_appendix.tex (tab:app_preflight_21)"],
        "values": {
            name: {"findings": d[name]["n"], "tally": d[name]["tally"], "rails": d[name]["rails"],
                   "families_emitted": len(d[name]["emitted_families"])}
            for name in ("naive", "recommended")
        },
        "method": ("preflight(DESIGNS[name]()) at 177f532 for name in {naive, recommended}; one cell "
                   "per (family, rail) for the 11 per-rail families and one cell per design for the "
                   "8 global and 2 GPIO families; rows follow the appendix multiplicity classes."),
    }


if __name__ == "__main__":
    build()

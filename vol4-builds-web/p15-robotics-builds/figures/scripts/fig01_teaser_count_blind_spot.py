"""Figure 1: count-level checks cannot see joint-slot permutations (so-101).

Every number on the figure is computed here from the pinned repository:

- the canonical 12-slot assignment sigma* is ``CANONICAL_JOINTS`` in
  ``builds/so-101/tools/verify_servos.py`` at 177f532;
- the draft assignment is ``CANONICAL_JOINTS`` of the same file at the initial
  commit 2c78dc5 (leader J1/J2 inverted);
- the count check is ``validate_manifest`` run on a counts-only manifest
  (``mode == "counts"``), the joint invariant is ``validate_manifest`` run on the
  full 12-slot manifest built as in the paper's appendix (variant, its 7.4 V
  nominal voltage and its gear ratio per slot);
- the 7,920 / 1 result enumerates every distinct arrangement of the multiset
  7 x C001, 2 x C044, 3 x C046 over the 12 slots and runs the joint invariant on
  each one.

Schematic specification diagram; no hardware was bought, built or powered.
"""
from __future__ import annotations

import itertools
import math
from collections import Counter

import _common as C
from _pinned import PIN, load_module, repo_rel

STEM = "fig01_teaser_count_blind_spot"
SERVO_TOOL = "builds/so-101/tools/verify_servos.py"
DRAFT = "2c78dc5"


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def _manifest(vs, variants):
    """12-slot manifest exactly as the appendix procedure builds it."""
    m = vs.build_sample_manifest()
    for entry, v in zip(m["servos"], variants):
        entry["variant"] = v
        entry["gear_ratio"] = vs.VARIANT_SPECS[v]["gear_ratio"]
        entry["voltage_v"] = vs.VARIANT_SPECS[v]["nominal_voltage_v"]
    return m


def _counts_manifest(vs, variants):
    m = vs.build_sample_manifest()
    del m["servos"]
    m["counts"] = dict(Counter(variants))
    return m


def _arrangements(slots, counts):
    """Every distinct arrangement of a multiset over `slots` positions."""
    (va, na), (vb, nb), (vc, _nc) = counts
    idx = range(slots)
    for pos_a in itertools.combinations(idx, na):
        rest = [i for i in idx if i not in pos_a]
        for pos_b in itertools.combinations(rest, nb):
            out = [vc] * slots
            for i in pos_a:
                out[i] = va
            for i in pos_b:
                out[i] = vb
            yield tuple(out)


def compute():
    vs = load_module(SERVO_TOOL, "verify_servos_%s" % PIN)
    vd = load_module(SERVO_TOOL, "verify_servos_%s" % DRAFT, rev=DRAFT)
    slots = [(j.arm, j.joint_idx) for j in vs.CANONICAL_JOINTS]
    assert slots == [("follower", k) for k in range(1, 7)] + [("leader", k) for k in range(1, 7)]
    assert [(j.arm, j.joint_idx) for j in vd.CANONICAL_JOINTS] == slots
    names = [j.joint_name for j in vs.CANONICAL_JOINTS[:6]]
    canon = [j.required_variant for j in vs.CANONICAL_JOINTS]
    draft = [j.required_variant for j in vd.CANONICAL_JOINTS]
    ratio = {v: spec["gear_ratio"] for v, spec in vs.VARIANT_SPECS.items()}
    required = dict(vs.REQUIRED_VARIANT_COUNTS)

    # identical count vectors, different slots
    assert dict(Counter(canon)) == dict(Counter(draft)) == required == {"C001": 7, "C044": 2, "C046": 3}
    diff = [slots[i] for i in range(12) if canon[i] != draft[i]]
    assert diff == [("leader", 1), ("leader", 2)], diff

    count_ok = {}
    joint = {}
    for key, row in (("canonical", canon), ("draft", draft)):
        rc = vs.validate_manifest(_counts_manifest(vs, row))
        assert rc.summary["mode"] == "counts"
        count_ok[key] = rc.ok
        rj = vs.validate_manifest(_manifest(vs, row))
        joint[key] = (rj.ok, [(i.code, i.location) for i in rj.issues if i.severity == "ERROR"])
    assert count_ok == {"canonical": True, "draft": True}
    assert joint["canonical"] == (True, [])
    ok_d, errs = joint["draft"]
    assert not ok_d and len(errs) == 4
    assert sorted(errs) == sorted([
        ("WRONG_JOINT_VARIANT", "leader.J1 (shoulder_pan)"),
        ("WRONG_GEAR_RATIO", "leader.J1 (shoulder_pan)"),
        ("WRONG_JOINT_VARIANT", "leader.J2 (shoulder_lift)"),
        ("WRONG_GEAR_RATIO", "leader.J2 (shoulder_lift)"),
    ]), errs

    # exhaustive enumeration of the count-equivalence class
    total = math.factorial(12) // (math.factorial(7) * math.factorial(2) * math.factorial(3))
    accepted = []
    seen = 0
    for arr in _arrangements(12, (("C001", 7), ("C044", 2), ("C046", 3))):
        seen += 1
        if vs.validate_manifest(_manifest(vs, arr)).ok:
            accepted.append(arr)
    assert seen == total == 7920, (seen, total)
    assert accepted == [tuple(canon)], accepted

    return {
        "slots": slots, "joint_names": names, "canonical": canon, "draft": draft,
        "ratio": ratio, "required": required, "count_ok": count_ok,
        "draft_errors": errs, "class_size": seen, "accepted": len(accepted),
    }


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
FILL = {"C001": C.data_fill("neutral_mid"), "C044": C.data_fill("cobalt_mid"),
        "C046": C.data_fill("cobalt_light")}


def _chip(ax, x, y, h, verdict):
    """PASS/FAIL chip: the computed outcome of the check named to its left."""
    st = "head"
    w = C.measure(ax.figure, verdict, st) + 0.12
    if verdict == "PASS":
        fill, edge = C.PAPER, C.GREEN
    else:
        fill, edge = C.data_fill("vermilion_light"), C.VERMILION
    C.box(ax, x, y, w, h, [(verdict, st)], ha="center", pad=0.06, edge=edge, fill=fill,
          lw=0.9, r=0.03, name="chip@%.2f,%.2f" % (x, y))
    return w


WRAP_W = None  # set in draw()


def _lines_fit(fig, lines, width):
    for ln in lines:
        if ln is not None and C.line_width(fig, ln) > width:
            raise ValueError("line too wide (%.3f in > %.3f in): %r"
                             % (C.line_width(fig, ln), width, ln))


def draw(d, H):
    W = 4.6
    fig, ax = C.diagram("text", H)
    meas = lambda s, st="body": C.measure(fig, s, st)  # noqa: E731

    left, right = 0.05, W - 0.05
    group_gap, gap = 0.14, 0.035
    pitch = (right - left - group_gap + gap) / 12.0
    cw = pitch - gap
    xs = [left + k * pitch + (group_gap if k >= 6 else 0.0) for k in range(12)]
    ch = 0.30
    chip_h = 0.165
    cap7 = C.CAP * 7 * C.PT

    # group headers with a hairline rule beneath
    y = H - 0.075 - cap7
    for name, ks in (("follower arm", range(0, 6)), ("leader arm", range(6, 12))):
        gx0, gx1 = xs[ks[0]], xs[ks[-1]] + cw
        C.put(ax, (gx0 + gx1) / 2.0, y, name, "head", ha="center")
        C.line(ax, [(gx0, y - 0.05), (gx1, y - 0.05)], color=C.HAIR, lw=0.6)
    y -= 0.05

    def caption(y_top, label, rev, count_ok, joint_ok, extra=None):
        """Row caption: name, revision, and the two computed verdicts."""
        y0 = y_top - chip_h
        base = y0 + chip_h / 2.0 - cap7 / 2.0
        C.put_runs(ax, left, base, [(label, "head"), ("  " + rev, "note")])
        x = xs[3] + 0.02
        C.put(ax, x, base, "count check", "body")
        _chip(ax, x + meas("count check") + 0.06, y0, chip_h, "PASS" if count_ok else "FAIL")
        x = xs[6]
        C.put(ax, x, base, "joint invariant", "body")
        wj = _chip(ax, x + meas("joint invariant") + 0.06, y0, chip_h,
                   "PASS" if joint_ok else "FAIL")
        if extra:
            C.put(ax, x + meas("joint invariant") + 0.06 + wj + 0.06, base, extra, "ink")
        return y0

    def cells(y_top, tag, variants, flag):
        y0 = y_top - ch
        for k, v in enumerate(variants):
            hot = k in flag
            C.box(ax, xs[k], y0, cw, ch, [(v, "head"), (d["ratio"][v], "ink")], ha="center",
                  pad=0.02, fill=FILL[v], edge=C.VERMILION if hot else C.SLATEDEEP,
                  lw=1.2 if hot else 0.5, r=0.03, name="%s:%d" % (tag, k))
        return y0

    flag = [k for k in range(12) if d["canonical"][k] != d["draft"][k]]
    hot = " and ".join("L%d" % d["slots"][k][1] for k in flag)

    # top row: caption above its cells
    y = caption(y - 0.07, "canonical σ*", PIN, d["count_ok"]["canonical"], True)
    y = cells(y - 0.05, "canonical", d["canonical"], ())
    # shared slot strip between the rows
    strip = 0.17
    for k, (arm, idx) in enumerate(d["slots"]):
        C.put(ax, xs[k] + cw / 2.0, y - strip / 2.0 - cap7 / 2.0,
              ("F" if arm == "follower" else "L") + str(idx), "body", ha="center")
    y -= strip
    # bottom row: cells, caption below
    y = cells(y, "draft", d["draft"], flag)
    y = caption(y - 0.05, "initial draft", DRAFT, d["count_ok"]["draft"], False,
                extra="%d errors on %s" % (len(d["draft_errors"]), hot))

    # footer: honesty stamp only (legend and enumeration details live in the LaTeX caption)
    lines = [
        [("Schematic specification diagram pinned to %s; no hardware built." % PIN, "honest")],
    ]
    _lines_fit(fig, lines, right - left)
    cap_top = y - 0.10
    C.text_block(ax, left, cap_top, lines)
    bottom = cap_top - C.block_height(lines) - C.DESC * 7 * C.PT
    return fig, bottom


def build():
    d = compute()
    fig, bottom = C.fit_height(lambda h: draw(d, h), 3.0)
    C.save(fig, STEM)
    return {
        "stem": STEM,
        "width": "text",
        "bottom_clearance_in": round(bottom, 3),
        "sources": [repo_rel(SERVO_TOOL), "robotics-builds@%s:%s" % (DRAFT, SERVO_TOOL)],
        "values": {
            "canonical_sigma_star": d["canonical"],
            "draft_2c78dc5": d["draft"],
            "count_vector": d["required"],
            "count_check_ok": d["count_ok"],
            "draft_joint_invariant_errors": ["%s @ %s" % e for e in d["draft_errors"]],
            "count_equivalent_assignments": d["class_size"],
            "joint_invariant_accepted": d["accepted"],
        },
        "method": ("validate_manifest at 177f532 on counts-only and 12-slot manifests "
                   "(appendix procedure: variant, 7.4 V nominal voltage, gear ratio per slot); "
                   "exhaustive enumeration of the 7920 arrangements of 7 x C001, 2 x C044, 3 x C046."),
    }


if __name__ == "__main__":
    build()

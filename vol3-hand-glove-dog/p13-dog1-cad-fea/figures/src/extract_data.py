"""Extract every number plotted in fig02 and fig06-fig11.

Sources are read without modification:
  * dog1 at the pinned commit, through git show / git archive (see _common.py);
  * this paper's evidence/ files, only for values that dog1 itself does not record;
  * the council score table, for fig11.

Every row carries a citation (dog1@27fecef:path:line, or paper:path:line) and a source_kind:
  dog1            transcribed from a committed dog1 file; the line is found by exact token match
  recomputed      computed here from pinned dog1 code or data
  derived         arithmetic on located values (ratios, the x1.05 factor)
  paper-evidence  present only in this paper's evidence files, not in dog1
  council-tsv     read from the council score table

Writes figures/data/: fig02_capstan.json, fig06_refinement.csv, fig07_bore_slip.csv, fig08_gp_stress.csv,
fig09_holds.csv, fig09_side.csv, fig10_printset.csv, fig11_scores.csv and extract_summary.json.
"""
import sys

sys.dont_write_bytecode = True

import csv  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402

import _common as C  # noqa: E402

DATA = C.DATA_DIR
DEC = "dog1:docs/decisions.md"
DOSSIER = "paper:evidence/dossier.md"
AUDIT = "dog1:tests/test_audit_20261207_cad.py"
TOL_RECOMPUTED = 0.0006   # 3-decimal transcriptions must agree with the rerun to rounding

# --------------------------------------------------------------------------- locating values
_LINES = {}


def lines_of(ref):
    if ref not in _LINES:
        kind, path = ref.split(":", 1)
        if kind == "dog1":
            text = C.pinned_text(path)
        elif kind == "paper":
            text = (C.PAPER_DIR / path).read_text(encoding="utf-8").replace("\r\n", "\n")
        else:
            raise ValueError(ref)
        _LINES[ref] = text.split("\n")
    return _LINES[ref]


def citation(ref, line):
    kind, path = ref.split(":", 1)
    return C.cite(path, line) if kind == "dog1" else "paper:%s:%d" % (path, line)


def _token(value):
    plain = str(value).replace(",", "")
    alts = {plain}
    ip, _, fp = plain.partition(".")
    if ip.lstrip("-").isdigit() and len(ip.lstrip("-")) > 3:
        alts.add("{:,}".format(int(ip)) + ("." + fp if fp else ""))
    body = "|".join(re.escape(a) for a in sorted(alts, key=len, reverse=True))
    return re.compile(r"(?<![0-9.,])(?:%s)(?!\.?[0-9])" % body)


def locate(ref, values, keywords=(), start=1, stop=None):
    """Citation of the first line in [start, stop] holding every value (exact tokens) and keyword."""
    pats = [_token(v) for v in values]
    for i, line in enumerate(lines_of(ref), start=1):
        if i < start:
            continue
        if stop is not None and i > stop:
            break
        if all(p.search(line) for p in pats) and all(k in line for k in keywords):
            return citation(ref, i)
    raise AssertionError("%s not found together in %s" % (values, ref))


def q3(x):
    return float(Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


# --------------------------------------------------------------------------- rerun cross-check
_OG = None


def og(location, family, bc, c, drum="b"):
    """Full-precision value from the instrumented rerun (run_instrumented_fea.py), h = 2.0 mm."""
    global _OG
    if _OG is None:
        _OG = C.read_json(DATA / "instrumented_run.json")["og_results"]
    key = "%s%s%s%s_total_mm" % ("a_pos_out_" if family == "A+" else "", bc,
                                 {0.0: "", 0.025: "_slip025", 0.05: "_slip05"}[c],
                                 "_drum_a" if drum == "a" else "")
    return float(_OG[location][key])


def checked(value, location, family, bc, c):
    rec = og(location, family, bc, c)
    if abs(rec - value) > TOL_RECOMPUTED:
        raise AssertionError("rerun %s %s %s c=%s gives %.4f, decisions.md %.3f" % (location, family, bc, c, rec, value))
    return rec


# --------------------------------------------------------------------------- fig06
FIG06_HEADER = ["panel", "structure", "family", "location", "bc", "h_mm", "c_mm", "value_mm", "kind",
                "source_kind", "citation", "rerun_mm"]


def fig06():
    rows = []
    h2 = locate(DEC, ["0.681", "0.688", "0.693", "0.729", "0.736", "0.788"], start=2560)
    for loc, bc, v in (("bearing_seat", "coupled_clamped", 0.681), ("bearing_seat", "coupled_elast20k", 0.688),
                       ("bearing_seat", "coupled_series", 0.693), ("bearing_seat", "static_pinned", 0.729),
                       ("back_wall", "coupled_series", 0.736), ("back_wall", "static_pinned", 0.788)):
        rows.append(["a", "carrier_fl", "A+", loc, bc, 2.0, 0.0, v, "point", "dog1", h2,
                     checked(v, loc, "A+", bc, 0.0)])
    h43 = locate(DEC, ["0.561", "0.570", "0.595", "0.590", "0.620", "118,953"], start=2560)
    for loc, bc, v, kind in (("bearing_seat", "coupled_range", 0.561, "range_lo"),
                             ("bearing_seat", "coupled_range", 0.570, "range_hi"),
                             ("bearing_seat", "static_pinned", 0.595, "point"),
                             ("back_wall", "coupled_series", 0.590, "point"),
                             ("back_wall", "static_pinned", 0.620, "point")):
        rows.append(["a", "carrier_fl", "A+", loc, bc, round(4.0 / 3.0, 6), 0.0, v, kind, "dog1", h43, None])
    a4 = locate(DEC, ["0.803", "0.807"], keywords=("all4",), start=2560)
    for loc, bc, v in (("bearing_seat", "static_pinned", 0.803), ("back_wall", "coupled_series", 0.807)):
        rows.append(["a", "carrier_fl", "all4", loc, bc, 2.0, 0.0, v, "point", "dog1", a4,
                     checked(v, loc, "all4", bc, 0.0)])
    rows.append(["a", "carrier_fl", "all4", "bearing_seat", "static_pinned", round(4.0 / 3.0, 6), 0.0, 0.652, "point",
                 "paper-evidence", locate(DOSSIER, ["0.652", "0.662"], keywords=("static_pinned",)), None])
    rows.append(["a", "carrier_fl", "all4", "back_wall", "coupled_series", round(4.0 / 3.0, 6), 0.0, 0.644, "point",
                 "paper-evidence", locate(DOSSIER, ["0.644", "0.656"], keywords=("coupled_series",)), None])

    hip_groups = ((2.0, ("0.740", "0.738", "0.726", "0.718"), "`h = 2.0 mm` (`0.740"),
                  (1.5, ("0.772", "0.765", "0.738", "0.723"), "`h = 1.5 mm` (**`0.772"),
                  (1.25, ("0.754", "0.771", "0.746", "0.730"), "`h = 1.25 mm` (`0.754"))
    bcs = ("static_pinned", "coupled_clamped", "coupled_elast20k", "coupled_series")
    df_cite = C.cite("cad/build_hip.py", C.find_line("cad/build_hip.py", "df = (1.05 if"))
    for h, vals, key in hip_groups:
        cit = locate(DEC, vals, keywords=(key,))
        for bc, v in zip(bcs, vals):
            rows.append(["b", "hip_front", "A+", "upper_inboard_bolt_only", bc, h, 0.0, float(v), "point", "dog1", cit, None])
            if h == 2.0:
                rows.append(["b", "hip_front", "A+", "upper_inboard_bolt_only", bc, h, 0.0, round(1.05 * float(v), 4),
                             "factor105", "derived", df_cite, None])
    for h, vals, key in ((1.5, ("0.817", "0.832", "0.804"), "BOTH `h = 1.5 mm`"),
                         (1.25, ("0.7997", "0.832", "0.807"), "AND `h = 1.25 mm`")):
        cit = locate(DEC, vals, keywords=(key,))
        for bc, v in zip(("static_pinned", "coupled_clamped", "coupled_elast20k"), vals):
            rows.append(["b", "hip_front", "all4", "upper_inboard_bolt_only", bc, h, 0.0, float(v), "point", "dog1", cit, None])
    cit = locate(DOSSIER, ["0.783", "0.794", "0.770"], keywords=("all4",))
    for bc, v in zip(("static_pinned", "coupled_clamped", "coupled_elast20k"), (0.783, 0.794, 0.770)):
        rows.append(["b", "hip_front", "all4", "upper_inboard_bolt_only", bc, 2.0, 0.0, v, "point", "paper-evidence", cit, None])
    C.write_csv(DATA / "fig06_refinement.csv", FIG06_HEADER, rows)

    a_rows = {(r[2], r[3], r[4], r[5]): r[7] for r in rows if r[0] == "a" and r[8] == "point"}
    drops = [1.0 - a_rows[("A+", loc, bc, round(4.0 / 3.0, 6))] / a_rows[("A+", loc, bc, 2.0)]
             for loc, bc in (("bearing_seat", "static_pinned"), ("back_wall", "coupled_series"), ("back_wall", "static_pinned"))]
    meta = {
        "carrier_hex": {"h2.0": 34369, "h4/3": 118953,
                        "citation": [locate(DEC, ["34,369"], keywords=("Joint A motor-pad-fixed",)), h43]},
        "carrier_dof_h2.0": C.read_json(DATA / "carrier_mesh.json"),
        "hip_hex": {"h2.0": 58681, "h1.5": 136367, "h1.25": 235760,
                    "citation": locate(DEC, ["58,681", "136,367", "235,760"])},
        "carrier_drop_pct": {"min": round(100 * min(drops), 1), "max": round(100 * max(drops), 1),
                             "documented": "~16-21%", "citation": locate(DEC, ["170"], keywords=("~16-21%",))},
        "factor105": {"citation": df_cite,
                      "test": C.cite("tests/test_audit_20261207_cad.py",
                                     C.find_line("tests/test_audit_20261207_cad.py", "m[key_ui] * 1.05 <="))},
        "gate_mm": 0.800,
        "gate_rule": "0.80 x CAPSTAN_RUNNING_GAP (1.0 mm), the same limit in the carrier and hip gates",
        "gate_citation": [C.cite(f, C.find_line(f, "lim = 0.80 * P.CAPSTAN_RUNNING_GAP"))
                          for f in ("cad/build_carrier.py", "cad/build_hip.py")]
                         + [C.cite("cad/parameters.py", C.find_line("cad/parameters.py", "CAPSTAN_RUNNING_GAP = 1.0"))],
    }
    return rows, meta


# --------------------------------------------------------------------------- fig07
FIG07_HEADER = ["panel", "location", "bc", "drum", "h_mm", "c_mm", "value_mm", "plotted", "source_kind", "citation", "rerun_mm"]


def fig07():
    rows = []
    cit2 = locate(DEC, ["0.693", "0.729", "0.739", "0.788", "0.793", "0.798"], start=2560)
    for c, v in ((0.0, 0.788), (0.025, 0.793), (0.05, 0.798)):
        rows.append(["a", "back_wall", "static_pinned", "B", 2.0, c, v, 1, "dog1", cit2, checked(v, "back_wall", "A+", "static_pinned", c)])
    for c, v in ((0.0, 0.693), (0.025, 0.693), (0.05, 0.693)):
        rows.append(["a", "bearing_seat", "coupled_series", "B", 2.0, c, v, 1, "dog1", cit2, checked(v, "bearing_seat", "A+", "coupled_series", c)])
    for c, v in ((0.0, 0.729), (0.05, 0.739)):
        rows.append(["a", "bearing_seat", "static_pinned", "B", 2.0, c, v, 1, "dog1", cit2, checked(v, "bearing_seat", "A+", "static_pinned", c)])
    rerun = og("bearing_seat", "A+", "static_pinned", 0.025)
    rows.append(["a", "bearing_seat", "static_pinned", "B", 2.0, 0.025, q3(rerun), 0, "recomputed",
                 "figures/data/instrumented_run.json", rerun])
    cit43 = locate(DEC, ["0.595", "0.605", "0.620", "0.625", "0.630"], start=2560)
    for c, v in ((0.0, 0.620), (0.025, 0.625), (0.05, 0.630)):
        rows.append(["b", "back_wall", "static_pinned", "B", round(4.0 / 3.0, 6), c, v, 1, "dog1", cit43, None])
    for c, v in ((0.0, 0.595), (0.05, 0.605)):
        rows.append(["b", "bearing_seat", "static_pinned", "B", round(4.0 / 3.0, 6), c, v, 1, "dog1", cit43, None])
    C.write_csv(DATA / "fig07_bore_slip.csv", FIG07_HEADER, rows)
    return rows


# --------------------------------------------------------------------------- fig08
FIG08_HEADER = ["kind", "metric", "case", "h_mm", "value_mpa", "source_kind", "citation"]


def fig08():
    rows = []
    bolt = locate(DEC, ["13.4", "5.6", "12.9", "16.5", "6.0", "16.2"], keywords=("washer pads ONLY",))
    for metric, v20, v15 in (("vm_peak", 13.4, 16.5), ("vm_p995", 5.6, 6.0), ("sxx_max", 12.9, 16.2)):
        rows.append(["value", metric, "bolt_only_washer_pads", 2.0, v20, "dog1", bolt])
        rows.append(["value", metric, "bolt_only_washer_pads", 1.5, v15, "dog1", bolt])
    core = locate(DEC, ["8.7", "9.5", "4.0", "6.9"], keywords=("Ungrounded core-footprint bonded",))
    rows.append(["value", "vm_peak", "core_footprint_bonded", 2.0, 8.7, "dog1", core])
    rows.append(["value", "vm_peak", "core_footprint_bonded", 1.5, 9.5, "dog1", core])
    hip = "cad/build_hip.py"
    start = C.find_line(hip, "def hip_fea_gate_checks")
    for metric, needle, v in (("vm_peak", 'mh["bolt_only_pinned_landing_stress_gp_mpa"] <= 30.0', 30.0),
                              ("vm_p995", 'mh["bolt_only_pinned_landing_stress_p995_gp_mpa"] <= 15.0', 15.0),
                              ("sxx_max", 'mh["bolt_only_pinned_landing_sigma_xx_max_mpa"] <= 18.0', 18.0)):
        rows.append(["gate", metric, "bolt_only_washer_pads", "", v, "dog1", C.cite(hip, C.find_line(hip, needle, start))])
    test = "tests/test_audit_20261207_cad.py"
    rows.append(["gate_superseded", "sxx_max", "bolt_only_washer_pads", "", 15.0, "dog1",
                 C.cite(test, C.find_line(test, 'assert m["bolt_only_pinned_landing_sigma_xx_max_mpa"] <= 15.0'))])
    C.write_csv(DATA / "fig08_gp_stress.csv", FIG08_HEADER, rows)
    return rows


# --------------------------------------------------------------------------- fig09
FIG09_HEADER = ["group", "item", "demand", "capacity", "unit", "ratio", "ratio_label", "test", "decorator",
                "source_kind", "citation"]
SIDE_HEADER = ["hold", "detail", "test", "decorator"]


def _decorator_block(path, def_name):
    lines = lines_of("dog1:" + path)
    d = next(i for i, ln in enumerate(lines, 1) if ln.startswith("def %s(" % def_name))
    k = d - 1
    while k > 0 and not lines[k - 1].lstrip().startswith("@pytest.mark.xfail"):
        k -= 1
    if k == 0:
        raise AssertionError("no xfail decorator above %s" % def_name)
    block = "\n".join(lines[k - 1:d])
    if "strict=True" not in block:
        raise AssertionError("%s is not a strict xfail" % def_name)
    return k, d


def _ratio(demand, capacity):
    r = Decimal(str(demand)) / Decimal(str(capacity))
    return float(r), str(r.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def strict_xfail_inventory():
    out = []
    for path in sorted(p for p in C.pinned_ls("tests") if p.endswith(".py")):
        lines = lines_of("dog1:" + path)
        for i, ln in enumerate(lines, 1):
            if ln.lstrip().startswith("@pytest.mark.xfail"):
                block = "\n".join(lines[i - 1:i + 3])
                if "strict=True" in block:
                    j = i
                    while not lines[j - 1].lstrip().startswith("def "):
                        j += 1
                    name = lines[j - 1].strip().split("(")[0][4:]
                    out.append({"test": "%s::%s" % (path, name), "decorator": C.cite(path, i)})
    return out


def fig09(root):
    rows, side = [], []
    path = "tests/test_audit_20261207_cad.py"

    k, d = _decorator_block(path, "test_front_6801_within_branded_c0_under_d50_landing_full_stride_x330")
    test, deco = "%s::test_front_6801_within_branded_c0_under_d50_landing_full_stride_x330" % path, C.cite(path, k)
    for item, cap in (("SKF 915 N", "915"), ("NSK 1,040 N", "1,040"), ("Enduro 1,272 N", "1,272")):
        r, lab = _ratio(1461.2, cap.replace(",", ""))
        rows.append(["6801 static load", item, 1461.2, float(cap.replace(",", "")), "N", r, lab, test, deco, "dog1",
                     ";".join([locate(AUDIT, ["1,461.2"], start=k, stop=d), locate(AUDIT, [cap], start=k, stop=d)])])

    k, d = _decorator_block(path, "test_unkeyed_m4_hip_shear_slip_and_x0_chassis_splice_within_limits")
    test, deco = "%s::test_unkeyed_m4_hip_shear_slip_and_x0_chassis_splice_within_limits" % path, C.cite(path, k)
    for item, dem in (("outer-edge pivot", "663.0"), ("lip-centroid pivot", "708.5")):
        r, lab = _ratio(dem, 625)
        rows.append(["M4 splice bolt tension", item, float(dem), 625.0, "N", r, lab, test, deco, "dog1",
                     ";".join([locate(AUDIT, [dem], start=k, stop=d),
                               locate(AUDIT, ["625"], keywords=("625 N",), start=k, stop=d)])])

    k, d = _decorator_block(path, "test_small_drum_b_path_a_working_fatigue_sf_reaches_1_5")
    test, deco = "%s::test_small_drum_b_path_a_working_fatigue_sf_reaches_1_5" % path, C.cite(path, k)
    for item, sf in (("304 SS M3 tap, bonded", "1.173"), ("52100 shaft", "1.485")):
        r, lab = _ratio(1.5, sf)
        rows.append(["DE-Goodman fatigue (1.5/SF)", item, 1.5, float(sf), "SF", r, lab, test, deco, "dog1",
                     locate(AUDIT, [sf], start=k, stop=d)])

    sys.path.insert(0, str(root))
    import cad.build_battery as B  # noqa: E402
    import cad.parameters as P  # noqa: E402
    fuse = round(float(B.fuse_lead_mm()), 3)
    fuse_max = float(P.FUSE_LEAD_MAX)
    assert abs(fuse - 173.5) < 0.05 and fuse_max == 150.0, (fuse, fuse_max)
    k, d = _decorator_block("tests/test_cad.py", "test_the_fuse_sits_within_150_mm_of_the_adapter")
    r, lab = _ratio(fuse, fuse_max)
    rows.append(["Fuse lead length", "adapter to fuse", fuse, fuse_max, "mm", r, lab,
                 "tests/test_cad.py::test_the_fuse_sits_within_150_mm_of_the_adapter", C.cite("tests/test_cad.py", k),
                 "recomputed", ";".join([C.cite("cad/build_battery.py", C.find_line("cad/build_battery.py", "def fuse_lead_mm")),
                                         locate(DEC, ["173.5"], keywords=("fuse_lead_mm()",))])])

    k, d = _decorator_block(path, "test_hip_block_elastic_core_washer_pads_only_within_80pct_running_gap")
    test, deco = "%s::test_hip_block_elastic_core_washer_pads_only_within_80pct_running_gap" % path, C.cite(path, k)
    for item, dem in (("h = 2.0 mm", "0.858"), ("h = 2.5 mm", "0.882")):
        r, lab = _ratio(dem, "0.800")
        rows.append(["Washer-pads-only elastic core", item, float(dem), 0.800, "mm", r, lab, test, deco, "dog1",
                     locate(AUDIT, [dem], start=k, stop=d)])

    spec = importlib.util.spec_from_file_location("dog1_bom_total", root / "bom" / "total.py")
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    bought, replaced = T.totals(T.load(root / "bom" / "bom.csv"))
    assert (bought, replaced) == (Decimal("2506.45"), Decimal("2561.45")), (bought, replaced)
    assert T.BUDGET_USD == Decimal("2200.00")
    k1, _ = _decorator_block("tests/test_bom.py", "test_check3_both_totals_within_budget")
    budget_cite = C.cite("bom/total.py", C.find_line("bom/total.py", "BUDGET_USD = Decimal"))
    for item, val in (("as bought", bought), ("with Pi 4 replacement", replaced)):
        r, lab = _ratio(val, T.BUDGET_USD)
        rows.append(["BOM total", item, float(val), float(T.BUDGET_USD), "USD", r, lab,
                     "tests/test_bom.py::test_check3_both_totals_within_budget", C.cite("tests/test_bom.py", k1),
                     "recomputed", ";".join([C.cite("bom/total.py", C.find_line("bom/total.py", "def totals")), budget_cite,
                                             locate(DEC, ["2,506.45", "2,561.45"])])])
    C.write_csv(DATA / "fig09_holds.csv", FIG09_HEADER, rows)

    rt = "tests/test_rope_travel.py"
    k, _ = _decorator_block(rt, "test_small_drum_core_holds_the_wraps_and_the_travel")
    for joint in ("abad", "joint_a", "joint_b"):
        side.append(["D47 rope travel (%s)" % joint.replace("_", " "), "6.5 mm core holds the 5 wraps but no travel",
                     "%s::test_small_drum_core_holds_the_wraps_and_the_travel[%s]" % (rt, joint), C.cite(rt, k)])
    k, _ = _decorator_block(path, "test_motor_and_small_drum_assembly_clearance_no_deadlock")
    side.append(["Assembly catch-22", "motor-first and drum-first assembly both blocked",
                 "%s::test_motor_and_small_drum_assembly_clearance_no_deadlock" % path, C.cite(path, k)])
    k, _ = _decorator_block(path, "test_small_drum_bearings_and_set_screw_pin_within_static_c0_under_d50_landing")
    side.append(["Path (a) static overload", "693ZZ / motor bearing C0 and M3 pin exceeded under D50 landing",
                 "%s::test_small_drum_bearings_and_set_screw_pin_within_static_c0_under_d50_landing" % path, C.cite(path, k)])
    k, d = _decorator_block("tests/test_cad.py", "test_the_rope_surface_clears_the_drum_off_the_cap")
    locate("dog1:tests/test_cad.py", ["0.195"], start=k, stop=d)
    side.append(["D55 rim-corner crossing", "rope surface crosses the rim's inner corner by up to 0.195 mm",
                 "tests/test_cad.py::test_the_rope_surface_clears_the_drum_off_the_cap", C.cite("tests/test_cad.py", k)])
    C.write_csv(DATA / "fig09_side.csv", SIDE_HEADER, side)

    inv = strict_xfail_inventory()
    used = {r[7].split("[")[0] for r in rows} | {s[2].split("[")[0] for s in side}
    for entry in inv:
        entry["shown"] = entry["test"] in used
    return rows, side, inv


# --------------------------------------------------------------------------- fig10
FIG10_HEADER = ["part", "qty", "material", "volume_cm3", "extents_mm", "watertight", "fits_bed_as", "print_orientation",
                "stl", "stl_sha256", "step", "step_sha256", "cleared", "cleared_citation"]


def fig10():
    text = C.pinned_text("stl/manifest.csv")
    recs = list(csv.DictReader(io.StringIO(text)))
    asm = lines_of("dog1:docs/assembly.md")
    s = next(i for i, ln in enumerate(asm, 1) if "**Safe to print now**" in ln)
    e = next(i for i, ln in enumerate(asm, 1) if i > s and "**Hold**" in ln)
    block = " ".join(asm[s - 1:e])
    head = block.split("**Hold**")[0]
    head = head.split("):", 1)[1]   # skip the "(after regenerating ... `cam_mount` and `ebox_lid`):" proviso
    cleared = list(dict.fromkeys(re.findall(r"`([a-z_]+)`", head)))
    cleared_cite = "%s-%d" % (C.cite("docs/assembly.md", s), e)
    stls = set(C.pinned_ls("stl"))
    rows = []
    for r in recs:
        stl, step = "stl/%s.stl" % r["part"], "stl/step/%s.step" % r["part"]
        assert stl in stls and step in stls, r["part"]
        rows.append([r["part"], int(r["qty"]), r["material"], float(r["volume_cm3"]), r["extents_mm"], r["watertight"],
                     r["fits_bed_as"], r["print_orientation"], stl, C.sha256_bytes(C.pinned_bytes(stl)), step,
                     C.sha256_bytes(C.pinned_bytes(step)), r["part"] in cleared, cleared_cite if r["part"] in cleared else ""])
    n_qty = sum(r[1] for r in rows)
    vol = sum(r[1] * r[3] for r in rows)
    assert len(rows) == 28 and n_qty == 53 and abs(vol - 4329.4) < 0.05, (len(rows), n_qty, vol)
    assert sorted(cleared) == sorted(["cam_mount", "tof_mount", "ebox", "ebox_lid", "leg_crank", "leg_foot_cup"]), cleared
    assert sum(1 for r in rows if r[12]) == 6
    C.write_csv(DATA / "fig10_printset.csv", FIG10_HEADER, rows)
    return {"parts": len(rows), "qty": n_qty, "volume_cm3": round(vol, 2), "cleared": sorted(cleared),
            "cleared_citation": cleared_cite,
            "cleared_proviso": "after regenerating stl/ from this revision and measuring the section 7 parts for "
                               "cam_mount and ebox_lid (docs/assembly.md)",
            "manifest_sha256": C.sha256_bytes(C.pinned_bytes("stl/manifest.csv")),
            "stl_tolerance": {"linear_mm": 0.05, "angular_rad": 0.2,
                              "citation": "%s-%d" % (C.cite("cad/parameters.py", C.find_line("cad/parameters.py", "STL_LINEAR_TOL =")),
                                                     C.find_line("cad/parameters.py", "STL_ANGULAR_TOL ="))}}


# --------------------------------------------------------------------------- fig11
SEATS = {"antigravity_purdue/claude-opus-5-5": "Reviewer 1", "antigravity_purdue/gemini-4-carbon": "Reviewer 2",
         "antigravity_purdue/gemini-4-neon": "Reviewer 3"}


def fig11():
    # The council table is a live, append-only log shared with other projects, so a hash of the
    # whole file changes with every append. The record below hashes only the rows this figure
    # reads, re-serialised in a fixed order, which stays stable while those rows are unchanged.
    blob = C.COUNCIL_TSV.read_bytes()
    reader = csv.DictReader(io.StringIO(blob.decode("utf-8").replace("\r\n", "\n")), delimiter="\t")
    recs = list(reader)
    picked = [r for r in recs
              if r["repo"] == "dog1" and r["slice"] == "cad-docs" and 2 <= int(r["round"]) <= 10]
    picked.sort(key=lambda r: (int(r["round"]), r["seat_model"]))
    rows = [[int(r["round"]), SEATS[r["seat_model"]], int(r["score"]), r["verdict"], int(r["critical"]),
             int(r["major"]), int(r["minor"]), r["sha"]] for r in picked]
    rows.sort(key=lambda x: (x[0], x[1]))
    assert len(rows) == 27 and len({(x[0], x[1]) for x in rows}) == 27, len(rows)
    C.write_csv(DATA / "fig11_scores.csv", ["round", "seat", "score", "verdict", "critical", "major", "minor", "dog1_sha"], rows)
    cols = list(reader.fieldnames)
    canon = "".join("\t".join(r[k] for k in cols) + "\n" for r in picked)
    return {"tsv": C.COUNCIL_TSV_LABEL, "filter": "repo=dog1, slice=cad-docs, round 2-10",
            "rows_read": len(picked),
            "rows_sha256": C.sha256_bytes(canon.encode("utf-8")),
            "rows_sha256_definition": ("sha256 of the matching rows, sorted by (round, seat_model), each written "
                                       "as its fields in table column order joined by tabs and ended by a newline; "
                                       "no header line"),
            "whole_file_hash": "not recorded: the table is append-only and shared, so its hash changes with every append",
            "later_rounds": "dog1 cad-docs rows from round 11 on fall outside the filter and are not read"}


# --------------------------------------------------------------------------- fig02
Y_CUT_MM = 1e-3   # cut plane y = 0.001 mm: through the drum axis, just off the y = 0 vertex rows


def _chain_segments(segs, tol=1e-5):
    """Join (n, 2, 2) plane-section segments into closed loops (no networkx needed)."""
    import numpy as np
    from scipy.spatial import cKDTree
    pts = segs.reshape(-1, 2)
    parent = list(range(len(pts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in sorted(cKDTree(pts).query_pairs(tol)):
        a, b = find(i), find(j)
        if a != b:
            parent[max(a, b)] = min(a, b)
    node = np.array([find(i) for i in range(len(pts))]).reshape(-1, 2)
    adj = {}
    for k, (a, b) in enumerate(node):
        if a == b:
            continue
        adj.setdefault(int(a), []).append((int(b), k))
        adj.setdefault(int(b), []).append((int(a), k))
    bad = [n for n, nb in adj.items() if len(nb) != 2]
    if bad:
        raise AssertionError("section is not a set of closed loops (%d open nodes)" % len(bad))
    used, loops = set(), []
    for start in sorted(adj):
        if any(k in used for _, k in adj[start]):
            continue
        loop, prev, cur = [start], None, start
        while True:
            nxt = [(n, k) for n, k in adj[cur] if k not in used]
            if not nxt:
                break
            n, k = min(nxt)
            used.add(k)
            if n == start:
                break
            loop.append(n)
            prev, cur = cur, n
        loops.append([pts[i] for i in loop])
    return loops


def _canonical(loop):
    """Counter-clockwise, starting at the lexicographically smallest vertex, rounded to 1e-4 mm."""
    pts = [[round(float(z), 4), round(float(x), 4)] for z, x in loop]
    area = 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))
    if area < 0:
        pts = pts[::-1]
    k = min(range(len(pts)), key=lambda i: (pts[i][0], pts[i][1]))
    return pts[k:] + pts[:k]


def _section_loops(stl_path):
    import numpy as np
    import trimesh
    from trimesh.intersections import mesh_plane
    mesh = trimesh.load(io.BytesIO(C.pinned_bytes(stl_path)), file_type="stl")
    segs = np.asarray(mesh_plane(mesh, plane_normal=[0.0, 1.0, 0.0], plane_origin=[0.0, Y_CUT_MM, 0.0]))
    loops = [_canonical(lp) for lp in _chain_segments(segs[:, :, [2, 0]])]
    loops = [lp for lp in loops if len(lp) >= 3]
    loops.sort(key=lambda lp: (min(p[0] for p in lp), min(p[1] for p in lp), len(lp)))
    return {"stl": stl_path, "sha256": C.sha256_bytes(C.pinned_bytes(stl_path)),
            "plane": "y = %g mm (through the drum axis z)" % Y_CUT_MM, "segments": int(len(segs)),
            "faces": int(len(mesh.faces)), "bounds_mm": [[round(float(v), 4) for v in row] for row in mesh.bounds],
            "loops_zx_mm": loops}


def fig02(root):
    import cad.build_carrier as BC  # noqa: E402
    import cad.parameters as P  # noqa: E402
    par = "cad/parameters.py"

    def p(name, value=None, needle=None):
        v = getattr(P, name) if value is None else value
        return {"value": round(float(v), 6), "citation": C.cite(par, C.find_line(par, needle or ("%s =" % name)))}

    params = {n: p(n) for n in (
        "CAPSTAN_SMALL_DRUM_D_EFF", "CAPSTAN_LARGE_DRUM_D_EFF", "CAPSTAN_RATIO", "ROPE_DIAMETER", "ROPE_GROOVE_PITCH",
        "SMALL_DRUM_WRAPS", "SMALL_DRUM_CORE_D", "SMALL_DRUM_FLANGE_D", "LARGE_DRUM_RIM_R", "LARGE_DRUM_RIM_BAND",
        "LARGE_DRUM_HUB_D", "LARGE_DRUM_ANCHOR_LAND_DEG", "CAPSTAN_RUNNING_GAP", "CAPSTAN_CENTRE_DIST",
        "CAPSTAN_TANGENT_DEG", "PITCH_DRUM_SECTOR_DEG", "ABAD_DRUM_SECTOR_DEG", "SMALL_DRUM_B_SLEEVE_OD",
        "SMALL_DRUM_B_SLEEVE_ID", "SMALL_DRUM_B_SLEEVE_BORE_D", "SMALL_DRUM_BOSS_D", "SMALL_DRUM_B_HUB_EXT",
        "MOTOR_TESTED_TORQUE_NM", "CAPSTAN_EFFICIENCY", "CRANK_DRUM_CLOCK_DEG")}
    params["SMALL_DRUM_A_LENGTH"] = p("SMALL_DRUM_A_LENGTH", P.small_drum_length(0.0), "def small_drum_length")
    params["SMALL_DRUM_B_LENGTH"] = p("SMALL_DRUM_B_LENGTH", P.small_drum_length(P.SMALL_DRUM_B_HUB_EXT), "def small_drum_length")
    v = {k: d["value"] for k, d in params.items()}
    expect = {"CAPSTAN_RATIO": 9.6, "CAPSTAN_CENTRE_DIST": 80.95, "LARGE_DRUM_RIM_R": 69.7, "SMALL_DRUM_CORE_D": 13.5,
              "SMALL_DRUM_FLANGE_D": 20.5, "PITCH_DRUM_SECTOR_DEG": 229.25, "ABAD_DRUM_SECTOR_DEG": 159.25,
              "SMALL_DRUM_A_LENGTH": 17.5, "SMALL_DRUM_B_LENGTH": 35.5, "SMALL_DRUM_B_SLEEVE_OD": 8.0,
              "SMALL_DRUM_B_SLEEVE_ID": 5.0}
    for k, want in expect.items():   # sector sweeps are quoted to two decimals in the paper
        assert abs(v[k] - want) < (0.005 if k.endswith("SECTOR_DEG") else 1e-6), (k, v[k], want)
    # The paper quotes 39.62 deg; the committed value is 39.6256 deg (39.63 deg to two decimals).
    assert abs(v["CAPSTAN_TANGENT_DEG"] - 39.62) < 0.01, v["CAPSTAN_TANGENT_DEG"]
    r_l, r_s = v["CAPSTAN_LARGE_DRUM_D_EFF"] / 2.0, v["CAPSTAN_SMALL_DRUM_D_EFF"] / 2.0
    strand = math.sqrt(v["CAPSTAN_CENTRE_DIST"] ** 2 - (r_l - r_s) ** 2)
    t_max = v["MOTOR_TESTED_TORQUE_NM"] * v["CAPSTAN_RATIO"] * v["CAPSTAN_EFFICIENCY"]
    assert abs(strand - 51.6) < 0.05 and abs(t_max - 9.4176) < 1e-9, (strand, t_max)

    th = math.radians(v["CAPSTAN_TANGENT_DEG"])
    full = dict(BC._carrier_ab_load_vectors()[0])
    states = []
    for key, name in (("pre", "preload"), ("work+", "working (D52)"), ("32+", "hard landing (D50)"), ("0+", "slack-out (D50)")):
        b1, b2 = (float(x) for x in full["(B%s, A0)" % key][:2])
        t1 = 0.5 * (b1 / math.sin(th) + b2 / math.cos(th))
        t2 = 0.5 * (b1 / math.sin(th) - b2 / math.cos(th))
        states.append({"state": key, "label": name, "t1_n": round(t1, 6), "t2_n": round(t2, 6),
                       "torque_large_nm": round((t1 - t2) * r_l / 1000.0, 6)})
    want = {"pre": (100.0, 100.0), "work+": (167.7, 32.3), "32+": (345.0, 32.3), "0+": (345.0, 0.0)}
    for s in states:   # the load vectors are T1/T2 resolved through sin/cos; inversion is exact to ~1e-6 N
        assert abs(s["t1_n"] - want[s["state"]][0]) < 1e-4 and abs(s["t2_n"] - want[s["state"]][1]) < 1e-4, s
        s["t1_n"], s["t2_n"] = round(s["t1_n"], 4), round(s["t2_n"], 4)
    bc_path = "cad/build_carrier.py"
    tension_cite = "%s-%d" % (C.cite(bc_path, C.find_line(bc_path, "def _carrier_ab_load_vectors")),
                              C.find_line(bc_path, "(\"0-\", (345.0 * s_th, -345.0 * c_th)),"))
    return {
        "params": params,
        "derived": {"free_strand_mm": round(strand, 4), "t_max_nm": round(t_max, 6),
                    "t_max_formula": "MOTOR_TESTED_TORQUE_NM x CAPSTAN_RATIO x CAPSTAN_EFFICIENCY",
                    "r_large_eff_mm": r_l, "r_small_eff_mm": r_s},
        "tension_states": states, "tension_citation": tension_cite,
        "tension_inversion": "T1 = (b1/sin(theta) + b2/cos(theta))/2, T2 = (b1/sin(theta) - b2/cos(theta))/2, "
                             "b1 radial and b2 tangential components from _carrier_ab_load_vectors()",
        "sections": {"A": _section_loops("stl/capstan_small_drum_a.stl"), "B": _section_loops("stl/capstan_small_drum_b.stl")},
        "sleeve_note": "8 x 5 mm 304 SS sleeve over the full drum length (17.5 mm A, 35.5 mm B): "
                       + C.cite(par, C.find_line(par, "SMALL_DRUM_B_SLEEVE_OD =")),
        "sources": [C.source_record(par), C.source_record(bc_path), C.source_record("stl/capstan_small_drum_a.stl"),
                    C.source_record("stl/capstan_small_drum_b.stl")],
    }


# --------------------------------------------------------------------------- main
def main():
    out = {"commit": C.COMMIT, "tools": C.tool_versions()}
    rows6, out["fig06"] = fig06()
    rows7 = fig07()
    rows8 = fig08()
    with C.pinned_tree(("cad", "bom")) as root:
        rows9, side9, inv = fig09(root)
        cap = fig02(root)
    C.write_json(DATA / "fig02_capstan.json", cap)
    out["fig09"] = {"strict_xfail_inventory": inv,
                    "not_shown": [e for e in inv if not e["shown"]]}
    out["fig10"] = fig10()
    out["fig11"] = fig11()
    out["counts"] = {"fig06": len(rows6), "fig07": len(rows7), "fig08": len(rows8), "fig09": len(rows9),
                     "fig09_side": len(side9)}
    C.write_json(DATA / "extract_summary.json", out)
    print("extract_data: fig06 %d rows, fig07 %d, fig08 %d, fig09 %d + %d side, %d strict xfails (%d not shown)"
          % (len(rows6), len(rows7), len(rows8), len(rows9), len(side9), len(inv), len(out["fig09"]["not_shown"])))
    print("fig10:", out["fig10"]["parts"], "parts,", out["fig10"]["qty"], "printed,", out["fig10"]["volume_cm3"], "cm3")
    print("fig02 tension states:", [(s["state"], s["t1_n"], s["t2_n"]) for s in cap["tension_states"]])
    print("fig02 sections: A %d loops, B %d loops" % (len(cap["sections"]["A"]["loops_zx_mm"]), len(cap["sections"]["B"]["loops_zx_mm"])))


if __name__ == "__main__":
    main()

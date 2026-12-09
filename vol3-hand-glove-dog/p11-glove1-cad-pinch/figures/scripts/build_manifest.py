r"""Build figures/figure_manifest.json for tk2026p11 (glove1 CAD and pinch clearance) and check what it records.

The manifest lists, in figure order (the order of the includes in sections/*.tex):
- each figure: its LaTeX environment and lines, size, outputs, script, local imports, data, gates, a summary of
  the sources it cites, curated key numbers and the ids of its open flags;
- every file under figures/data: SHA-256, size, the script and command that write it, the figures that read it;
- every file under figures/scripts with its role, the reproduce steps in order, and the values derived for the flags;
- every open flag: a caption, include, body, data, rubric or re-render recommendation for the paper text, with the
  lines it concerns (role: caption, include, label, table, table caption or body) and its evidence, resolved from
  the sidecars, plate records, data files, glove1 revision trees, paper sections, design system and scripts.
The builder never edits a .tex file; flags are recommendations.

Checks (every problem is collected and printed, and nothing is written if there is one):
- sections/*.tex include exactly the ten stems, once each and in figure order, each in a [t] figure or figure*
  environment (figure* exactly for 6.5 in figures) with one \caption and one \label{fig:<stem>}, at the lines of
  the FIGS table below (move FIGS and the flag lines together when the paper changes);
- each sidecar is current: schema, stem, script, command; the script, p11common.py, helper, import and data
  SHA-256s match the disk; the script selects Agg; its gates passed with every check; the outputs (and the plate
  record of a plate) exist and are newer than the script and its local imports (skip with --no-mtime);
- every source a sidecar or plate record cites exists in the pinned revision tree or in sections/, with its
  SHA-256 and line range; fig04 bar provenance and fig02 claim evidence (with the enclosing function) too;
- every data file has a producer whose source names it, and is read by a figure or feeds another data file;
- every command the manifest prints runs a script under figures/scripts that spells out its subcommand and options,
  and every file under figures/scripts is a figure script, a helper a figure imports or a known tool;
- every flag line holds its quoted text (whitespace-normalised) and every evidence reference resolves;
- the manifest text has no absolute path, banned hex or reviewer codename.

Usage:
    python3 -B figures/scripts/build_manifest.py [--check] [--no-mtime] [--allow-changed-text]
--check writes nothing and compares the manifest it would write with the one on disk (first differing line).
--allow-changed-text records a flag whose quoted text left its line as status "text-changed" instead of failing.
Run order: the figure scripts, this builder, audit_figures.py --json figures/figure_audit.json, then this builder
with --check. Rebuild after any change to an output, script, datum, section, this file or the audit.
Needs P11_REV_ROOT (the folder made by extract_revisions.sh) and the figure-script environment; not PyMuPDF.
Exit codes: 0 when written (or identical under --check); 1 on any problem or on a --check difference.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

import p11common as pc  # noqa: E402
from audit_figures import (AGG_RE, BANNED_HEX_RE, CODENAME_RE, INCLUDE_RE, LOCAL, MANIFEST_SCHEMA,  # noqa: E402
                           include_flag, includes, local_imports, sha256)

BUILDER = Path(__file__).resolve()
AUDIT = pc.SCRIPTS / "audit_figures.py"
MANIFEST = pc.FIGDIR / "figure_manifest.json"
DS_REL = "../../_design_system"  # the design system, relative to the paper folder
VALUE_MAX = 400  # longest JSON value copied into an evidence or key-number record
MISSING = object()

# number, stem, script, subject, (section, begin, include, caption, label, end) lines of its environment
FIGS = [
    (1, "fig_hero_glove1_size_m_l_exoskeleton_cad_plate", "fig01_hero_plate.py",
     "Hero plate: glove1 size M and L exoskeleton CAD at provisional R12 (digital render)",
     ("03", 11, 13, 14, 15, 16)),
    (2, "fig_cad_verification_pipeline_and_oracles", "fig02_pipeline.py",
     "CAD verification pipeline and oracles (diagram)", ("03", 140, 142, 143, 144, 145)),
    (3, "fig_admissible_domain_abduction_taper_and_boundary_witnesses", "fig03_admissible_domain.py",
     "Admissible flexion–abduction slice, abduction taper and boundary witnesses", ("04", 77, 79, 80, 81, 82)),
    (4, "fig_elbow_stack_lane_cross_sections_r10_r11_r12", "fig04_elbow_stack.py",
     "Elbow and coupler stack lanes, R10 → R11 → R12 (schematic)", ("05", 11, 13, 14, 15, 16)),
    (5, "fig_outer_finger_flexed_abducted_pinch_clearance_heatmap_before_after_outboard_elbow_step",
     "fig05_heatmaps.py", "Outer-finger pinch clearance heat maps, R11 vs R12", ("06", 14, 16, 17, 18, 19)),
    (6, "fig_witness_pose_3d_clearance_surface_before_after", "fig06_witness_surfaces.py",
     "Witness poses with 3D clearance surfaces, R11 vs R12 (digital render)", ("06", 26, 28, 29, 30, 31)),
    (7, "fig_neighbor_clearance_minima_by_revision_family_and_size", "fig07_neighbor_minima.py",
     "Neighbour clearance minima by revision, family and size", ("06", 38, 40, 41, 42, 43)),
    (8, "fig_clearance_delta_maps_and_pip_slices", "fig08_delta_and_slices.py",
     "Clearance delta maps, PIP slices, ring–pinky bounds, neighbour-posture panels", ("09", 37, 39, 40, 41, 42)),
    (9, "fig_thumb_ip_servo_clearance_vs_thumb_mcp_onset", "fig09_thumb_ip.py",
     "Thumb IP servo clearance vs thumb MCP onset", ("09", 49, 51, 52, 53, 54)),
    (10, "fig_review_round_convergence_cad_r1_r11", "fig10_review_convergence.py",
     "Review-round convergence, CAD rounds R1–R11", ("09", 61, 63, 64, 65, 66)),
]
BY_STEM = {f[1]: f for f in FIGS}
BY_NUM = {f[0]: f for f in FIGS}

_P5 = "panels.%s_%s_pip100_nbmcp-10_nbpip0.refined_min.d_links_fcl"
_D8 = "d.r12_M_F4_pip100_%s.refined_min.d_links_fcl"
# Curated sidecar numbers (dotted paths into each sidecar's "numbers") copied into figures[*].key_numbers.
KEY_NUMBERS = {
    1: ["breadth_parameter_mm", "palm_dimensions.M.width_mm", "palm_dimensions.L.width_mm",
        "heights_above_dorsum_mm.deck_top", "heights_above_dorsum_mm.rack_cover_top",
        "arm_lengths_mm.link1_pin_to_pin", "arm_lengths_mm.link2_pin_to_ball", "witness.d_links_fcl_mm",
        "witness.d_links_exact_mm", "witness.r11_d_links_fcl_mm", "inset.magnification"],
    2: ["r10_tests_collected", "r11_tests_collected", "r12_tests_collected", "r11_strict_xfail_items",
        "r11_strict_xfail_tests", "r11_stl_files", "r12_stl_files", "r11_es_starts_per_family",
        "r12_es_starts_per_family"],
    3: ["witnesses.r10_M_F4_es.value_mm", "witnesses.r10_M_F1_es.value_mm", "witnesses.r11_M_F4_min.value_mm",
        "witnesses.r11_M_F1_min.value_mm", "witnesses.r11_L_F1_min.value_mm",
        "witnesses.r12_M_F4_barrel.value_mm", "r11_es_sigma0_deg"],
    4: ["r10_index_elbow_stack_mm", "r10_index_elbow_dowel_mm", "r10_index_coupler_stack_mm",
        "r11_index_elbow_stack_mm", "r12_index_elbow_stack_mm", "r12_ring_elbow_stack_mm",
        "r12_ring_coupler_stack_mm", "r12_ring_tip_tilt_measured_deg", "mismatch_count"],
    5: [_P5 % (rev, pan) for rev in ("r11", "r12") for pan in ("M_F1", "M_F4", "L_F1", "L_F4")]
       + ["colour_scale.clip_above_mm", "links_floor_mm"],
    6: ["panels.%s.%s.fcl_mm" % (w, rev) for w in ("M_F4_min", "M_F1_min", "L_F1_min") for rev in ("r11", "r12")]
       + ["view.mm_per_in", "scale_bar.mm"],
    7: ["empty_cells", "reference_lines_mm.margin", "reference_lines_mm.links_floor", "reference_lines_mm.arm_floor"],
    8: ["c.M.r11_min_links_fcl", "c.L.r11_min_links_fcl", "c.M.r12_min_links_fcl", "c.L.r12_min_links_fcl",
        "b.binding.r12_F1.binding_pip"]
       + [_D8 % t for t in ("nbmcp+0_nbpip20", "nbmcp+20_nbpip20", "nbmcp+0_nbpip30")],
    9: ["ridge_min_mm", "floor_mm", "x_range_deg", "r12_onset_bound_thumb_mcp_deg.M",
        "r12_onset_bound_thumb_mcp_deg.L"],
    10: ["scores_A_B_C.R11", "critical_major_sums.R11", "nul_bytes"],
}

# Data producers: commands as a reader would type them from the paper folder.
GATE_CMD = {stage: "python3 -B figures/scripts/gate.py %s" % stage for stage in ("witness", "slices")}
SWEEP_ALL = "python3 -B figures/scripts/p11sweep.py all --jobs 12 [--skip-existing]"
FREEZE_CMD = ("python3 -B figures/scripts/freeze_council_scores.py --seats A=<seat>,B=<seat>,C=<seat> "
              "--snapshot-bytes 351691 <audit folder>/council_scores.tsv")
EXTRACT_CMD = "GLOVE1=<glove1 clone> P11_REV_ROOT=<empty folder> sh figures/scripts/extract_revisions.sh"
# file name under figures/data -> (script, text the script must contain, command or None for the plain script)
FIXED_PRODUCERS = {
    "gate_log.json": ("gate.py", 'GATE_LOG = pc.DATADIR / "gate_log.json"',
                      "%s, then %s (each stage records its section)" % (GATE_CMD["witness"], GATE_CMD["slices"])),
    "witnesses.json": ("gate.py", 'WITNESS_JSON = pc.DATADIR / "witnesses.json"', GATE_CMD["witness"]),
    "council_scores_glove1_cad_docs.tsv": ("freeze_council_scores.py",
                                           'SUBSET = pc.DATADIR / "council_scores_glove1_cad_docs.tsv"', FREEZE_CMD),
    "council_scores_r1_r11_clean.csv": ("freeze_council_scores.py",
                                        'CLEAN = pc.DATADIR / "council_scores_r1_r11_clean.csv"', FREEZE_CMD),
    "council_scores_freeze.json": ("freeze_council_scores.py",
                                   'FREEZE = pc.DATADIR / "council_scores_freeze.json"', FREEZE_CMD),
    "fig02_counts.json": ("fig02_pipeline.py", 'DATA = pc.DATADIR / "fig02_counts.json"', None),
    "fig04_plate_intervals.json": ("fig04_elbow_stack.py", 'DATA = pc.DATADIR / "fig04_plate_intervals.json"', None),
    "fig06_surface.json": ("fig06_witness_surfaces.py", 'pc.dump_json(pc.DATADIR / "fig06_surface.json", surface)',
                           None),
    "fig07_minima.json": ("fig07_neighbor_minima.py", 'OUT_JSON = pc.DATADIR / "fig07_minima.json"', None),
    "fig09_thumb_ip.json": ("fig09_thumb_ip.py", 'OUT_JSON = pc.DATADIR / "fig09_thumb_ip.json"', None),
    "fig10_series.json": ("fig10_review_convergence.py", 'OUT_JSON = pc.DATADIR / "fig10_series.json"', None),
}
WITNESS_REV_NEEDLE = 'pc.dump_json(pc.DATADIR / ("witness_%s.json" % rev), out)'
SWEEP_TAG_NEEDLE = '"%s_%s_%s_pip%d_nbmcp%+d_nbpip%d" % (rev, size, fam, round(pip), round(nb_mcp), round(nb_pip))'
SWEEP_NEEDLES = {"npz": 'np.savez_compressed(SWEEPDIR / ("%s.npz" % tag)',
                 "json": 'pc.dump_json(SWEEPDIR / ("%s.json" % tag), meta)'}
PINKY_NEEDLES = {"csv": '("pinky_%s_%s.csv" % (rev, size))',
                 "json": 'pc.dump_json(SWEEPDIR / ("pinky_%s_%s.json" % (rev, size)), meta)'}
PANEL_CMD = "python3 -B figures/scripts/p11sweep.py panel --rev %s --size %s --fam %s --pip %g --nb-mcp %g --nb-pip %g"
PINKY_CMD = "python3 -B figures/scripts/p11sweep.py pinky --rev %s --size %s"

HOUSE_STYLE = [
    "Inter for every glyph, embedded as TrueType (FontFile2); 7 to 8 pt text at print size (visual_rubric.md)",
    "tk_plot_style palette, plate tones and line weights; PDF Creator tk_plot_style",
    "widths 6.5 in (figure*, wide) or 4.6 in (figure, text); PNG at 300 dpi, 600 dpi for colour plates",
    "opaque RGB PNGs with paper-white corners and no ink within 1 pt of the trim; PDFs without /SMask, "
    "without /CA or /ca below 1 and without Type 3 fonts",
    "every figure script selects the headless Agg backend and writes a <stem>.json sidecar (plus "
    "<stem>.plate.json for colour plates) with paper-relative paths only",
]
NOTES = [
    "The macosx matplotlib backend truncates figure sizes to whole pixels at figure.dpi, so every figure script "
    "selects Agg; audit_figures.py checks it.",
    "R12 (9564dd1) is provisional. The latest verified state is audit20261207/glove1-cad-docs-r16 at 5b4fff2; "
    "re-render the R12 figures there once review converges (open flag g-rerender).",
    "Open flags are recommendations for the paper text and its includes; this builder and the figure scripts never "
    "edit sections/*.tex.",
    "The council seat mapping is withheld; figures/data/council_scores_freeze.json stores only its SHA-256.",
    "Every SHA-256 here is of the file on disk when the manifest was built; audit_figures.py re-checks the output, "
    "script, import, data, section, builder and audit hashes.",
]


class Ctx:
    """State shared by the checks: problems, file caches, revision roots, sidecars, line roles, derived values."""

    def __init__(self, args):
        self.args = args
        self.problems = []
        self.changed = set()  # flag ids whose quoted text left its line (--allow-changed-text)
        self._lines, self._json, self._sha = {}, {}, {}
        self.roots = {}
        for rev in pc.COMMITS:
            try:
                self.roots[rev] = pc.rev_root(rev)
            except SystemExit as exc:
                self.problem("revision tree %s: %s" % (rev, exc))
        self.secfile = {}  # "03" -> "03_system_and_parametric_cad.tex"
        self.roles = {}  # ("sections/<file>", line) -> caption | include | label | table | table caption
        self.side, self.plate, self.side_text = {}, {}, {}
        self.claims = {}
        self.derived = {}
        self.ref_cache = {}
        self.tools = None  # tool versions shared by every sidecar (set by check_figures)

    def problem(self, msg):
        self.problems.append(msg)

    def lines(self, path):
        key = str(path)
        if key not in self._lines:
            self._lines[key] = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
        return self._lines[key]

    def load(self, path):
        key = str(path)
        if key not in self._json:
            self._json[key] = json.loads(Path(path).read_text(encoding="utf-8"))
        return self._json[key]

    def sha(self, path):
        key = str(path)
        if key not in self._sha:
            self._sha[key] = sha256(path)
        return self._sha[key]


def norm(text):
    return " ".join(str(text).split())


def parse_lines(spec):
    """'143-146' or '84, 194' (hyphen or en dash) -> the line numbers."""
    out = []
    for part in str(spec).split(","):
        part = part.strip()
        if not part:
            continue
        lo, _, hi = part.replace("–", "-").partition("-")
        out.extend(range(int(lo), int(hi or lo) + 1))
    return out


def dig(obj, path):
    """Value at a dotted path (or a list of keys) in nested dicts and lists; MISSING when absent."""
    cur = obj
    for part in (path if isinstance(path, (list, tuple)) else str(path).split(".")):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and re.fullmatch(r"-?\d+", str(part)) and -len(cur) <= int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return MISSING
    return cur


def with_value(rec, value, see="the file"):
    """rec plus the value, or a note of its size when its JSON is longer than VALUE_MAX characters."""
    text = json.dumps(value, ensure_ascii=False, default=pc._jsonable)
    if len(text) <= VALUE_MAX:
        rec["value"] = value
    else:
        rec["value_omitted"] = "%d characters of JSON; see %s" % (len(text), see)
    return rec


def file_rec(ctx, path):
    p = Path(path)
    return {"path": pc.rel(p), "sha256": ctx.sha(p), "bytes": p.stat().st_size}


def rev_of(commit):
    """Revision key (r10, r11, r12) of a short or full pinned commit, else None."""
    commit = str(commit)
    for rev, full in pc.COMMITS.items():
        if len(commit) >= 7 and full.startswith(commit):
            return rev
    return None


# ----------------------------------------------------------------------------------------------- LaTeX sources

BEGIN_RE = re.compile(r"^\s*\\begin\{(figure\*?)\}(?:\[([^\]]*)\])?")
END_FIGURE_RE = re.compile(r"\\end\{figure\*?\}")
TABLE_BEGIN_RE = re.compile(r"\\begin\{table\*?\}")
TABLE_END_RE = re.compile(r"\\end\{table\*?\}")
CAPTION_RE = re.compile(r"\\caption\s*[\[{]")


def is_comment(line):
    return line.lstrip().startswith("%")


def find_env(lines, at):
    """(begin, environment, placement, end) of the figure environment around line at (1-based), or None."""
    begin = env = place = None
    for j in range(at, 0, -1):
        text = lines[j - 1]
        if j < at and END_FIGURE_RE.search(text) and not is_comment(text):
            return None
        m = BEGIN_RE.match(text)
        if m:
            begin, env, place = j, m.group(1), m.group(2)
            break
    if begin is None:
        return None
    end_re = re.compile(r"\\end\{%s\}" % re.escape(env))
    for j in range(at, len(lines) + 1):
        if end_re.search(lines[j - 1]) and not is_comment(lines[j - 1]):
            return begin, env, place, j
    return None


def scan_tex(ctx):
    """Section files, line roles, and the environment of every figure include. Returns {number: env record}."""
    files = sorted((pc.PAPERDIR / "sections").glob("*.tex"))
    for p in files:
        code = p.name[:2]
        if not code.isdigit() or code in ctx.secfile:
            ctx.problem("sections/%s: section files must start with a unique two-digit number" % p.name)
            continue
        ctx.secfile[code] = p.name
    hits = []
    for p in files:
        rel = "sections/" + p.name
        in_table = False
        for i, line in enumerate(ctx.lines(p), 1):
            if is_comment(line):
                continue
            if TABLE_BEGIN_RE.search(line):
                in_table = True
            if in_table:
                ctx.roles[(rel, i)] = "table caption" if CAPTION_RE.search(line) else "table"
            if TABLE_END_RE.search(line):
                in_table = False
            for m in INCLUDE_RE.finditer(line):
                hits.append((rel, i, m))
    got = [m.group("stem") for _, _, m in hits]
    want = [f[1] for f in FIGS]
    if got != want:
        ctx.problem("sections/*.tex include %d figures/ files; expected the %d stems of FIGS once each, in figure "
                    "order (unexpected or misplaced: %s)" % (len(got), len(want),
                                                             sorted(set(got) ^ set(want)) or "order differs"))
    inc_all = includes()
    envs = {}
    for rel, i, m in hits:
        stem = m.group("stem")
        if stem not in BY_STEM or got.count(stem) != 1:
            continue
        num, _, _, _, table = BY_STEM[stem]
        lines = ctx.lines(pc.PAPERDIR / rel)
        env = find_env(lines, i)
        if env is None:
            ctx.problem("figure %d: the include at %s:%d is not inside a figure environment" % (num, rel, i))
            continue
        begin, name, place, end = env
        span = [j for j in range(begin, end + 1) if not is_comment(lines[j - 1])]
        caps = [j for j in span if CAPTION_RE.search(lines[j - 1])]
        labels = [j for j in span if "\\label{" in lines[j - 1]]
        mine = [j for j in labels if ("\\label{fig:%s}" % stem) in lines[j - 1]]
        if len(caps) != 1 or len(labels) != 1 or len(mine) != 1:
            ctx.problem("figure %d: %s:%d-%d needs exactly one \\caption and one \\label{fig:%s} (found %d captions, "
                        "%d labels)" % (num, rel, begin, end, stem, len(caps), len(labels)))
            continue
        code = rel[len("sections/"):][:2]
        lines_got = (code, begin, i, caps[0], mine[0], end)
        if lines_got != table:
            ctx.problem("figure %d: environment at %s lines %s, FIGS says %s (update FIGS and the flag lines "
                        "together)" % (num, rel, lines_got[1:], table))
        if place != "t":
            ctx.problem("figure %d: placement [%s] at %s:%d, expected [t]" % (num, place, rel, begin))
        inc = inc_all.get(stem)
        if inc is None or inc["tex"] != rel or inc["line"] != i:
            ctx.problem("figure %d: audit_figures.includes() does not see the include at %s:%d" % (num, rel, i))
            continue
        ctx.roles[(rel, caps[0])] = "caption"
        ctx.roles[(rel, i)] = "include"
        ctx.roles[(rel, mine[0])] = "label"
        envs[num] = {"file": rel, "environment": name, "placement": place, "begin_line": begin, "include_line": i,
                     "caption_line": caps[0], "label_line": mine[0], "end_line": end, "include": inc}
    ref_re = {f[1]: re.compile(r"fig:%s[},]" % re.escape(f[1])) for f in FIGS}
    for num, env in envs.items():
        stem = BY_NUM[num][1]
        found = []
        for p in files:
            rel = "sections/" + p.name
            for i, line in enumerate(ctx.lines(p), 1):
                if is_comment(line) or (rel == env["file"] and i == env["label_line"]):
                    continue
                if ref_re[stem].search(line):
                    found.append("%s:%d" % (rel, i))
        env["referenced_at"] = found
    return envs


# -------------------------------------------------------------------------------------- sidecars and sources

SRC_GLOVE1_RE = re.compile(r"^glove1@([0-9a-f]{7,40}):(.+?)(?::(\d+(?:[-–]\d+)?(?:,\s*\d+(?:[-–]\d+)?)*))?$")
SRC_PAPER_RE = re.compile(r"^(sections/[0-9a-z_]+\.tex):(\d+(?:[-–]\d+)?(?:,\s*\d+(?:[-–]\d+)?)*)$")
REF_RE = re.compile(r"^(?P<path>[^:@\s]+):(?P<lines>\d+(?:-\d+)?)@(?P<short>[0-9a-f]{7,40})"
                    r"(?: in (?P<func>[\w.]+))?$")
DEF_RE = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+(\w+)")


def resolve_at(ctx, at):
    """('sections/<file>', line) for '03:14' or 'sections/<file>:14'."""
    head, _, line = str(at).rpartition(":")
    rel = head if head.startswith("sections/") else "sections/" + ctx.secfile.get(head, head + "?")
    return rel, int(line)


def glove1_file(ctx, commit, path, what):
    """A file of a pinned revision tree, or None (a problem, unless the tree itself is missing)."""
    rev = rev_of(commit)
    if rev is None:
        ctx.problem("%s: commit %s is not a pinned revision" % (what, commit))
        return None
    root = ctx.roots.get(rev)
    if root is None:
        return None
    rp = Path(str(path))
    if rp.is_absolute() or ".." in rp.parts:
        ctx.problem("%s: %s is not a path inside the revision tree" % (what, path))
        return None
    p = root / rp
    if not p.is_file():
        ctx.problem("%s: %s is not in the %s tree (%s)" % (what, path, rev, pc.SHORT[rev]))
        return None
    return p


def lines_ok(ctx, p, spec, what):
    try:
        nums = parse_lines(spec)
    except ValueError:
        ctx.problem("%s: bad line range %r" % (what, spec))
        return False
    n = len(ctx.lines(p))
    if not nums or any(not 1 <= k <= n for k in nums):
        ctx.problem("%s: lines %s outside 1-%d of %s" % (what, spec, n, p.name))
        return False
    return True


def paper_lines_ok(ctx, rel, spec, what):
    p = pc.PAPERDIR / str(rel)
    if not str(rel).startswith("sections/") or not p.is_file():
        ctx.problem("%s: %s is not a paper section" % (what, rel))
        return False
    return spec is None or lines_ok(ctx, p, spec, what)


def check_source(ctx, src, what):
    """Origin ('glove1@<short>' or 'paper') of a sidecar or plate source that resolves, else None (problem)."""
    if isinstance(src, dict) and src.get("repo") == "glove1":
        p = glove1_file(ctx, src.get("commit", ""), src.get("path", ""), what)
        if p is None:
            return None
        rev = rev_of(src["commit"])
        if src.get("sha256") and ctx.sha(p) != src["sha256"]:
            ctx.problem("%s: SHA-256 of %s at %s differs from the record" % (what, src["path"], pc.SHORT[rev]))
            return None
        if src.get("lines") is not None and not lines_ok(ctx, p, src["lines"], what):
            return None
        return "glove1@" + pc.SHORT[rev]
    if isinstance(src, dict) and "paper" in src:
        return "paper" if paper_lines_ok(ctx, src["paper"], src.get("lines"), what) else None
    if isinstance(src, str):
        m = SRC_GLOVE1_RE.match(src)
        if m:
            p = glove1_file(ctx, m.group(1), m.group(2), what)
            if p is None or (m.group(3) and not lines_ok(ctx, p, m.group(3), what)):
                return None
            return "glove1@" + pc.SHORT[rev_of(m.group(1))]
        m = SRC_PAPER_RE.match(src)
        if m:
            return "paper" if paper_lines_ok(ctx, m.group(1), m.group(2), what) else None
    ctx.problem("%s: unrecognised source %r" % (what, str(src)[:80]))
    return None


def enclosing(lines, lineno):
    """Names of the def and class blocks around line lineno (1-based), innermost first, by indentation."""
    names = []
    text = lines[lineno - 1]
    indent = len(text) - len(text.lstrip())
    for j in range(lineno - 1, 0, -1):
        text = lines[j - 1]
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        ind = len(text) - len(text.lstrip())
        if ind < indent:
            m = DEF_RE.match(text)
            if m:
                names.append(m.group(1))
            indent = ind
            if ind == 0:
                break
    return names


def check_ref(ctx, ref, what):
    """'path:lines@commit[ in Class.func]' resolves in the pinned tree (and lies inside Class.func when named)."""
    if ref in ctx.ref_cache:
        return ctx.ref_cache[ref]
    ok = False
    m = REF_RE.match(str(ref))
    if not m:
        ctx.problem("%s: unrecognised reference %r" % (what, ref))
    else:
        p = glove1_file(ctx, m.group("short"), m.group("path"), what)
        if p is not None and lines_ok(ctx, p, m.group("lines"), what):
            ok = True
            if m.group("func"):
                names = enclosing(ctx.lines(p), parse_lines(m.group("lines"))[0])
                if any(part not in names for part in m.group("func").split(".")):
                    ctx.problem("%s: %s line %s is not inside %s (enclosing: %s)"
                                % (what, m.group("path"), m.group("lines"), m.group("func"),
                                   ".".join(reversed(names)) or "module level"))
                    ok = False
    ctx.ref_cache[ref] = ok
    return ok


def check_figures(ctx):
    """Sidecar, plate, output, provenance and source checks. Returns {number: partial figure record}."""
    common_sha = ctx.sha(pc.SCRIPTS / "p11common.py")
    gate_path = pc.DATADIR / "gate_log.json"
    gate_log = ctx.load(gate_path) if gate_path.is_file() else {}
    out, tools = {}, None
    for num, stem, script, _, _ in FIGS:
        what = "figure %d (%s)" % (num, script)
        files = {ext: pc.FIGDIR / ("%s.%s" % (stem, ext)) for ext in ("pdf", "png", "json")}
        missing = [p.name for p in files.values() if not p.is_file()]
        scr = pc.SCRIPTS / script
        if missing or not scr.is_file():
            ctx.problem("%s: missing %s" % (what, ", ".join(missing or [script])))
            continue
        side = ctx.load(files["json"])
        ctx.side[num] = side
        ctx.side_text[num] = files["json"].read_text(encoding="utf-8")
        rel_script = "figures/scripts/" + script
        if side.get("schema") != "tk-figure/1" or side.get("paper") != pc.PAPER or side.get("stem") != stem:
            ctx.problem("%s: sidecar schema, paper or stem is wrong" % what)
        if side.get("script") != rel_script or side.get("command") != "python3 -B " + rel_script:
            ctx.problem("%s: sidecar script or command is not %s" % (what, rel_script))
        if side.get("outputs") != ["figures/%s.pdf" % stem, "figures/%s.png" % stem]:
            ctx.problem("%s: sidecar outputs list is wrong" % what)
        if side.get("script_sha256") != ctx.sha(scr):
            ctx.problem("%s: script SHA-256 differs from the sidecar (re-run the script)" % what)
        if side.get("common_sha256") != common_sha:
            ctx.problem("%s: p11common.py SHA-256 differs from the sidecar (re-run the script)" % what)
        if not AGG_RE.search(scr.read_text(encoding="utf-8")):
            ctx.problem("%s: the script does not select the Agg backend" % what)
        mods = sorted(local_imports(scr) - {scr.stem})
        for key in ("helpers_sha256", "imports"):
            for name, digest in sorted((side.get(key) or {}).items()):
                if name[:-3] not in mods:
                    ctx.problem("%s: sidecar %s names %s, which the script does not import" % (what, key, name))
                elif ctx.sha(pc.SCRIPTS / name) != digest:
                    ctx.problem("%s: %s SHA-256 differs from the sidecar (re-run the script)" % (what, name))
        data = side.get("data") or []
        for d in data:
            p = pc.PAPERDIR / str(d.get("path"))
            if not p.is_file() or ctx.sha(p) != d.get("sha256"):
                ctx.problem("%s: data %s is missing or its SHA-256 differs from the sidecar" % (what, d.get("path")))
        if side.get("data_file") and side["data_file"] not in [d.get("path") for d in data]:
            ctx.problem("%s: data_file %s is not in the sidecar data list" % (what, side["data_file"]))
        gates = {}
        for stage, on in sorted((side.get("gate") or {}).items()):
            if on is not True:
                continue
            rec = gate_log.get(stage) or {}
            checks = rec.get("checks") or []
            passed = sum(1 for c in checks if c.get("pass") is True)
            if rec.get("pass") is not True or not checks or passed != len(checks):
                ctx.problem("%s: gate %s did not pass with every check (figures/data/gate_log.json)" % (what, stage))
            gates[stage] = {"pass": rec.get("pass") is True, "checks": len(checks), "checks_passed": passed}
        if side.get("honesty") != pc.HONESTY:
            ctx.problem("%s: sidecar honesty differs from p11common.HONESTY" % what)
        if tools is None:
            tools = side.get("tools")
        elif side.get("tools") != tools:
            ctx.problem("%s: tool versions differ from the first sidecar's" % what)
        w_in, h_in = float(side["output"]["width_in"]), float(side["output"]["height_in"])
        width_class = ("wide" if abs(w_in - pc.WIDTH["wide"]) < 1e-6
                       else "text" if abs(w_in - pc.WIDTH["text"]) < 1e-6 else None)
        if width_class is None:
            ctx.problem("%s: width %g in is neither 6.5 in nor 4.6 in" % (what, w_in))
        outputs = {ext: file_rec(ctx, p) for ext, p in files.items()}
        written = list(files.values())
        if side.get("kind") == "plate":
            pj = pc.FIGDIR / (stem + ".plate.json")
            if not pj.is_file():
                ctx.problem("%s: plate record %s missing" % (what, pj.name))
            else:
                plate = ctx.load(pj)
                ctx.plate[num] = plate
                honesty = plate.get("honesty") or ""
                if plate.get("schema") != "tk-plate/1" or plate.get("stem") != stem:
                    ctx.problem("%s: plate record schema or stem is wrong" % what)
                if "digital render" not in honesty or "not a photograph" not in honesty:
                    ctx.problem("%s: plate honesty must say digital render and not a photograph" % what)
                if side.get("plate") != "figures/%s.plate.json" % stem:
                    ctx.problem("%s: sidecar plate key does not name the plate record" % what)
                outputs["plate_json"] = file_rec(ctx, pj)
                written.append(pj)
        if not ctx.args.no_mtime:
            newest = max([scr] + [LOCAL[m] for m in mods], key=lambda p: p.stat().st_mtime)
            if min(p.stat().st_mtime for p in written) < newest.stat().st_mtime:
                ctx.problem("%s: %s was edited after the outputs were written (re-run the script)"
                            % (what, newest.name))
        side_src = list(side.get("sources") or [])
        plate_src = list((ctx.plate.get(num) or {}).get("sources") or [])
        origins = Counter()
        for k, (kind, s) in enumerate([("sidecar", s) for s in side_src] + [("plate", s) for s in plate_src]):
            origin = check_source(ctx, s, "%s %s source %d" % (what, kind, k))
            if origin:
                origins[origin] += 1
        out[num] = {
            "kind": side.get("kind"),
            "size_in": [w_in, h_in],
            "width_class": width_class,
            "png_dpi": side["output"]["png_dpi"],
            "outputs": outputs,
            "script": {"path": rel_script, "sha256": ctx.sha(scr), "command": side.get("command")},
            "local_imports": {m + ".py": ctx.sha(LOCAL[m]) for m in mods},
            "data": [{"path": d.get("path"), "sha256": d.get("sha256")} for d in data],
            "gates": gates,
            "sources": {"sidecar": len(side_src), "plate": len(plate_src), "checked": sum(origins.values()),
                        "by_origin": dict(sorted(origins.items()))},
            "honesty": side.get("honesty"),
            "sidecar_notes": len(side.get("notes") or []),
        }
    ctx.tools = tools
    return out


def check_bars(ctx):
    """fig04: every bar's STL SHA-256 and every parameter-provenance line resolve in the pinned trees."""
    path = pc.DATADIR / "fig04_plate_intervals.json"
    if not path.is_file():
        ctx.problem("figures/data/fig04_plate_intervals.json is missing")
        return {}
    bars = ctx.load(path).get("bars") or []
    stl_ok, refs = 0, set()
    for k, bar in enumerate(bars):
        what = "fig04 bar %d (%s %s %s)" % (k, bar.get("revision"), bar.get("finger"), bar.get("lane"))
        rev = bar.get("revision")
        if rev not in pc.COMMITS or bar.get("commit") != pc.COMMITS[rev]:
            ctx.problem("%s: revision and commit are not a pinned pair" % what)
            continue
        if bar.get("param_match") is not True:
            ctx.problem("%s: the parametric interval does not match the STL section" % what)
        p = glove1_file(ctx, pc.COMMITS[rev], bar.get("stl", ""), what)
        if p is not None:
            if ctx.sha(p) == bar.get("stl_sha256"):
                stl_ok += 1
            else:
                ctx.problem("%s: SHA-256 of %s differs from the record" % (what, bar.get("stl")))
        for ref in bar.get("param_provenance") or []:
            if check_ref(ctx, ref, what + " provenance"):
                refs.add(ref)
    return {"fig04_bars": len(bars), "fig04_bar_stl_sha256_checked": stl_ok,
            "fig04_provenance_lines_checked": len(refs)}


def trimmed_snippet(ctx, fa):
    """(text, found): a fig02 found_at snippet without the partial words at its ends, and whether its line still
    holds it (when it does not, the raw snippet comes back)."""
    rel, line = resolve_at(ctx, fa.get("at"))
    p = pc.PAPERDIR / rel
    lines = ctx.lines(p) if p.is_file() else []
    snip = norm(fa.get("snippet", ""))
    text = norm(lines[line - 1]) if 1 <= line <= len(lines) else ""
    idx = text.find(snip) if snip else -1
    if idx < 0:
        return snip, False
    words = snip.split(" ")
    if idx > 0 and text[idx - 1] != " ":
        words = words[1:]
    end = idx + len(snip)
    if end < len(text) and text[end] != " ":
        words = words[:-1]
    return (" ".join(words) or snip), True


def check_claims(ctx):
    """fig02: every claim's found_at line still holds its snippet; every evidence reference resolves."""
    path = pc.DATADIR / "fig02_counts.json"
    if not path.is_file():
        ctx.problem("figures/data/fig02_counts.json is missing")
        return {}
    found = refs = 0
    for c in ctx.load(path).get("claims") or []:
        key = c.get("key")
        ctx.claims[key] = c
        for fa in c.get("found_at") or []:
            if trimmed_snippet(ctx, fa)[1]:
                found += 1
            elif not ctx.args.allow_changed_text:
                ctx.problem("fig02 claim %s: %s no longer holds the recorded snippet" % (key, fa.get("at")))
        for ref in c.get("evidence") or []:
            if check_ref(ctx, ref, "fig02 claim %s evidence" % key):
                refs += 1
    return {"fig02_claims": len(ctx.claims), "fig02_claim_lines_checked": found,
            "fig02_claim_evidence_checked": refs}


# ------------------------------------------------------------------------------------------------- data files

def needle_line(ctx, script, needle, what):
    """Line of the first line of figures/scripts/<script> that contains needle, else None (problem)."""
    p = pc.SCRIPTS / script
    if p.is_file():
        for i, line in enumerate(ctx.lines(p), 1):
            if needle in line:
                return i
    ctx.problem("%s: figures/scripts/%s does not contain %r" % (what, script, needle))
    return None


def producer_for(ctx, p, name):
    """(script, needle, command, feeds) for figures/data/<name>, or None (problem)."""
    what = "figures/data/" + name
    if name in FIXED_PRODUCERS:
        script, needle, cmd = FIXED_PRODUCERS[name]
        return script, needle, cmd or "python3 -B figures/scripts/" + script, None
    if re.fullmatch(r"witness_r1[0-2]\.json", name):
        return "gate.py", WITNESS_REV_NEEDLE, GATE_CMD["witness"], "figures/data/witnesses.json"
    m = re.fullmatch(r"sweeps/(pinky_)?[^/]+\.(json|npz|csv)", name)
    if not m:
        ctx.problem("%s: no known producer" % what)
        return None
    meta_p = p.with_suffix(".json")
    if not meta_p.is_file():
        ctx.problem("%s: no companion %s" % (what, meta_p.name))
        return None
    meta = ctx.load(meta_p)
    rev = meta.get("rev")
    if rev not in pc.COMMITS or meta.get("commit") != pc.COMMITS[rev]:
        ctx.problem("%s: rev and commit in %s are not a pinned pair" % (what, meta_p.name))
        return None
    ext = m.group(2)
    if m.group(1):
        if p.stem != "pinky_%s_%s" % (rev, meta.get("size")) or ext not in PINKY_NEEDLES:
            ctx.problem("%s: name does not match the rev and size in %s" % (what, meta_p.name))
            return None
        return "p11sweep.py", PINKY_NEEDLES[ext], PINKY_CMD % (rev, meta["size"]), None
    try:
        tag = "%s_%s_%s_pip%d_nbmcp%+d_nbpip%d" % (rev, meta["size"], meta["family"], round(meta["flex_pip"]),
                                                   round(meta["nb_mcp"]), round(meta["nb_pip"]))
    except (KeyError, TypeError, ValueError):
        tag = None
    if tag != p.stem or ext not in SWEEP_NEEDLES:
        ctx.problem("%s: name does not match the tag recomputed from %s" % (what, meta_p.name))
        return None
    cmd = PANEL_CMD % (rev, meta["size"], meta["family"], meta["flex_pip"], meta["nb_mcp"], meta["nb_pip"])
    if meta.get("refined") is False:
        cmd += " --no-refine"
    return "p11sweep.py", SWEEP_NEEDLES[ext], cmd, None


def collect_data(ctx):
    """Every file under figures/data with its producer and readers."""
    needle_line(ctx, "p11sweep.py", SWEEP_TAG_NEEDLE, "sweep tags")
    used = {}
    for num, side in sorted(ctx.side.items()):
        for d in side.get("data") or []:
            used.setdefault(d.get("path"), []).append(num)
    out = []
    for p in sorted(q for q in pc.DATADIR.rglob("*") if q.is_file()):
        name = p.relative_to(pc.DATADIR).as_posix()
        rec = file_rec(ctx, p)
        prod = producer_for(ctx, p, name)
        feeds = None
        if prod:
            script, needle, cmd, feeds = prod
            line = needle_line(ctx, script, needle, rec["path"])
            rec["producer"] = {"script": "figures/scripts/" + script, "line": line, "command": cmd}
        rec["used_by"] = sorted(set(used.get(rec["path"], [])))
        if feeds:
            rec["feeds"] = feeds
        if not rec["used_by"] and not feeds:
            ctx.problem("%s: no figure reads it and it feeds no other data file" % rec["path"])
        out.append(rec)
    listed = {r["path"] for r in out}
    for path in sorted(set(used) - listed):
        ctx.problem("a sidecar lists data %s, which is not a file under figures/data" % path)
    return out


# --------------------------------------------------------------------------------------------- derived values

def derive(ctx):
    """Values computed from data files and sidecars for the flags, asserted where a flag's text relies on them."""
    d = ctx.derived
    d["latest_verified"] = dict(pc.LATEST_VERIFIED)
    scale = pc.WIDTH["text"] / pc.WIDTH["wide"]
    d["include_scale"] = {"scale": round(scale, 4), "7_pt_prints_at_pt": round(7 * scale, 2),
                          "8_pt_prints_at_pt": round(8 * scale, 2),
                          "note": "a 6.5 in figure included at \\textwidth (4.6 in under tk_series.sty)"}
    d["figures_rendered_at_r12"] = [n for n in sorted(ctx.side_text) if pc.SHORT["r12"] in ctx.side_text[n]]
    if not d["figures_rendered_at_r12"]:
        ctx.problem("derived: no sidecar names the provisional R12 commit")
    f4 = pc.DATADIR / "fig04_plate_intervals.json"
    if f4.is_file():
        derive_fig04(ctx, ctx.load(f4).get("bars") or [])
    side5 = ctx.side.get(5)
    if side5:
        counts, same = {}, True
        for pan in ("M_F1", "M_F4", "L_F1", "L_F4"):
            got = {}
            for rev in ("r11", "r12"):
                c = dig(side5.get("numbers") or {}, ["panels", "%s_%s_pip100_nbmcp-10_nbpip0" % (rev, pan), "counts"])
                keys = ("no feasible neighbour placement", "infeasible (rider through a digit)")
                if not isinstance(c, dict) or not all(isinstance(c.get(k), int) for k in keys):
                    ctx.problem("derived: figure 5 sidecar has no status counts for %s %s" % (rev, pan))
                    continue
                got[rev] = {k: c[k] for k in keys}
            same = same and got.get("r11") == got.get("r12")
            counts[pan] = got.get("r11")
        if not same:
            ctx.problem("derived: figure 5 status counts differ between R11 and R12")
        want5 = {"M_F1": (84, 0), "M_F4": (73, 15), "L_F1": (114, 0), "L_F4": (99, 0)}
        got5 = {pan: tuple((c or {}).get(k) for k in ("no feasible neighbour placement",
                                                      "infeasible (rider through a digit)"))
                for pan, c in counts.items()}
        if got5 != want5:
            ctx.problem("derived: figure 5 status counts %s differ from those flag f05-grey-cells states %s"
                        % (got5, want5))
        d["fig05_status_counts"] = dict(counts, same_at_r11_and_r12=same)
    side8 = ctx.side.get(8)
    if side8:
        diffs = {}
        for tag in ("nbmcp+0_nbpip20", "nbmcp+0_nbpip30"):
            base = "d.r12_M_F4_pip100_%s" % tag
            low = dig(side8.get("numbers") or {}, base + ".refined_min.d_links_fcl")
            wit = dig(side8.get("numbers") or {}, base + ".marker.d_links_fcl_r12")
            if not all(isinstance(v, (int, float)) for v in (low, wit)):
                ctx.problem("derived: figure 8 sidecar lacks the (d) minimum or marker for %s" % tag)
                continue
            diffs[tag] = round(wit - low, 3)
            if diffs[tag] <= 0:
                ctx.problem("derived: figure 8 (d) %s witness is not above the posture minimum" % tag)
        d["fig08_witness_minus_posture_minimum_mm"] = diffs
    side10 = ctx.side.get(10)
    if side10:
        rows = dig(side10.get("numbers") or {}, "scores_A_B_C")
        vals = [v for row in (rows.values() if isinstance(rows, dict) else []) for v in (row or []) if v is not None]
        if not vals or min(vals) != 6:
            ctx.problem("derived: figure 10 lowest score is %s; flag f10-score-axis says 6" % (min(vals) if vals
                                                                                              else "missing"))
        else:
            d["fig10_min_score"] = min(vals)


def derive_fig04(ctx, bars):
    """R10 lane intervals and the link1 / link2-blade centres and steps from the measured STL sections."""
    iv = {}
    for b in bars:
        key = (b.get("revision"), b.get("finger"), b.get("lane"))
        if key in iv:
            ctx.problem("derived: fig04 has two bars for %s" % (key,))
        iv[key] = (round(float(b["x0"]), 4), round(float(b["x1"]), 4))
    r10 = {}
    for (rev, _, lane), x in sorted(iv.items()):
        if rev == "r10":
            r10.setdefault(lane, set()).add(x)
    lanes = {}
    for lane, xs in sorted(r10.items()):
        if len(xs) != 1:
            ctx.problem("derived: the R10 %s interval differs between fingers" % lane)
        lanes[lane] = list(sorted(xs)[0])
    want_lanes = {"coupler": [-1.25, 1.25], "link1_distal": [1.75, 4.25], "link2_arm": [-4.25, -1.75],
                  "link2_at_coupler_pin": [-4.25, -1.75], "link2_blade": [-1.25, 1.25], "link2_hub": [-4.25, 1.25]}
    if lanes != want_lanes:
        ctx.problem("derived: R10 lane intervals %s differ from those flag f04-body-r10 states %s" % (lanes, want_lanes))
    ctx.derived["r10_lane_intervals_mm"] = dict(lanes, note="arm-local X, the same for index, middle and ring")
    fingers, revs, link_lanes = ("index", "middle", "ring"), ("r10", "r11", "r12"), ("link1_distal", "link2_blade")
    centres = {}
    for lane in link_lanes:
        for rev in revs:
            for finger in fingers:
                x = iv.get((rev, finger, lane))
                if x is None:
                    ctx.problem("derived: fig04 has no %s bar for %s %s" % (lane, rev, finger))
                    return
                centres.setdefault(lane, {}).setdefault(rev, {})[finger] = round((x[0] + x[1]) / 2 + 0.0, 4)
    steps = {}
    for name, (a, b) in (("r12_minus_r10", ("r12", "r10")), ("r12_minus_r11", ("r12", "r11")),
                         ("r11_minus_r10", ("r11", "r10"))):
        per_lane = [{f: round(centres[lane][a][f] - centres[lane][b][f] + 0.0, 4) for f in fingers}
                    for lane in link_lanes]
        if per_lane[0] != per_lane[1]:
            ctx.problem("derived: link1 and link2-blade steps differ for %s" % name)
        steps[name] = per_lane[0]
    want = {"r12_minus_r10": {"index": 3.0, "middle": -1.5, "ring": -4.5},
            "r12_minus_r11": {"index": 4.5, "middle": 0.0, "ring": -3.0},
            "r11_minus_r10": {"index": -1.5, "middle": -1.5, "ring": -1.5}}
    if steps != want:
        ctx.problem("derived: link steps %s differ from the steps the flags state %s" % (steps, want))
    ctx.derived["link_centres_mm"] = dict(centres, note="arm-local X centre of each interval")
    ctx.derived["link_x_steps_mm"] = dict(steps, note="change of the link1-distal and link2-blade centres "
                                                       "(identical for both); outboard is +X for the index "
                                                       "finger and -X for the ring finger")


# ------------------------------------------------------------------------------------------ where and evidence

def where_rec(ctx, fid, at, text):
    """{at, role, text} for a paper line that must hold text (whitespace-normalised)."""
    rel, line = resolve_at(ctx, at)
    p = pc.PAPERDIR / rel
    lines = ctx.lines(p) if p.is_file() else []
    if not (1 <= line <= len(lines) and norm(text) in norm(lines[line - 1])):
        if ctx.args.allow_changed_text:
            ctx.changed.add(fid)
        else:
            ctx.problem("%s: %s:%d does not contain %r" % (fid, rel, line, text))
    return {"at": "%s:%d" % (rel, line), "role": ctx.roles.get((rel, line), "body"), "text": text}


def N(fig, key):
    return ("number", fig, key)


def PL(fig, key):
    return ("plate", fig, key)


def NT(fig, text):
    return ("note", fig, text)


def G1(ref, text):
    return ("glove1", ref, text)


def PP(at, text):
    return ("paper", at, text)


def DS(at, text):
    return ("design_system", at, text)


def SC(fig, text):
    return ("script", fig, text)


def SX(fig, text):
    return ("script_absent", fig, text)


def DA(name, key):
    return ("data", name, key)


def CL(key):
    return ("claim", key)


def DV(name):
    return ("derived", name)


def resolve(ctx, fid, ev):
    """One evidence reference as a manifest record, or None (problem)."""
    kind = ev[0]
    if kind in ("number", "plate"):
        _, num, key = ev
        src = (ctx.side.get(num) or {}).get("numbers") if kind == "number" else ctx.plate.get(num)
        value = dig(src or {}, key)
        if value is MISSING:
            ctx.problem("%s: %s %s is missing from figure %d" % (fid, kind, key, num))
            return None
        stem = BY_NUM[num][1]
        if kind == "number":
            return with_value({"kind": kind, "figure": num, "path": "figures/%s.json" % stem,
                               "key": "numbers." + key}, value)
        return with_value({"kind": kind, "figure": num, "path": "figures/%s.plate.json" % stem, "key": key}, value)
    if kind == "note":
        _, num, text = ev
        notes = (ctx.side.get(num) or {}).get("notes") or []
        idx = next((i for i, n in enumerate(notes) if norm(text) in norm(n)), None)
        if idx is None:
            ctx.problem("%s: no note of figure %d contains %r" % (fid, num, text))
            return None
        return {"kind": "sidecar_note", "figure": num, "path": "figures/%s.json" % BY_NUM[num][1], "index": idx,
                "text": text}
    if kind == "glove1":
        _, ref, text = ev
        short, path, spec = ref.split(":")
        p = glove1_file(ctx, short, path, fid)
        if p is None or not lines_ok(ctx, p, spec, fid):
            return None
        body = norm(" ".join(ctx.lines(p)[k - 1] for k in parse_lines(spec)))
        if norm(text) not in body:
            ctx.problem("%s: glove1@%s:%s:%s does not contain %r" % (fid, short, path, spec, text))
            return None
        return {"kind": "glove1", "at": "glove1@%s:%s:%s" % (pc.SHORT[rev_of(short)], path, spec), "text": text}
    if kind == "paper":
        _, at, text = ev
        return dict({"kind": "paper"}, **where_rec(ctx, fid, at, text))
    if kind == "design_system":
        _, at, text = ev
        name, _, line = at.rpartition(":")
        p = pc.DESIGN / name
        lines = ctx.lines(p) if p.is_file() else []
        if not (1 <= int(line) <= len(lines) and norm(text) in norm(lines[int(line) - 1])):
            ctx.problem("%s: %s/%s does not contain %r" % (fid, DS_REL, at, text))
            return None
        return {"kind": "design_system", "at": "%s/%s" % (DS_REL, at), "text": text}
    if kind in ("script", "script_absent"):
        _, num, text = ev
        script = BY_NUM[num][2]
        lines = ctx.lines(pc.SCRIPTS / script)
        if kind == "script":
            k = next((i for i, line in enumerate(lines, 1) if text in line), None)
            if k is None:
                ctx.problem("%s: figures/scripts/%s does not contain %r" % (fid, script, text))
                return None
            return {"kind": "script", "at": "figures/scripts/%s:%d" % (script, k), "text": text}
        if any(text.lower() in line.lower() for line in lines):
            ctx.problem("%s: figures/scripts/%s contains %r" % (fid, script, text))
            return None
        return {"kind": "script_absent", "path": "figures/scripts/" + script, "text": text}
    if kind == "data":
        _, name, key = ev
        p = pc.DATADIR / name
        value = dig(ctx.load(p), key) if p.is_file() else MISSING
        if value is MISSING:
            ctx.problem("%s: figures/data/%s has no %s" % (fid, name, key))
            return None
        return with_value({"kind": "data", "path": "figures/data/" + name, "key": key}, value)
    if kind == "claim":
        c = ctx.claims.get(ev[1])
        if c is None:
            ctx.problem("%s: fig02 claim %s is missing" % (fid, ev[1]))
            return None
        return {"kind": "claim", "path": "figures/data/fig02_counts.json", "key": ev[1], "status": c.get("status"),
                "note": c.get("note"), "evidence": list(dict.fromkeys(c.get("evidence") or []))}
    if kind == "derived":
        if ev[1] not in ctx.derived:
            ctx.problem("%s: derived value %s is missing" % (fid, ev[1]))
            return None
        return with_value({"kind": "derived", "name": ev[1], "key": "derived." + ev[1]}, ctx.derived[ev[1]],
                          see="derived.%s in this manifest" % ev[1])
    ctx.problem("%s: unknown evidence kind %r" % (fid, kind))
    return None


# ------------------------------------------------------------------------------------------------------ flags

FLAG_TYPES = ("caption", "include", "body", "data", "rubric", "rerender")
SEVERITIES = ("must", "should", "info")


def F(fid, figs, typ, sev, where, issue, suggest, evidence):
    return {"id": fid, "figures": list(figs), "type": typ, "severity": sev, "where": list(where), "issue": issue,
            "suggest": suggest, "evidence": list(evidence)}


def scanned(ctx, fid, needle):
    """(at, needle) for every non-comment section line that holds needle; an empty scan is a problem (or, with
    --allow-changed-text, marks the flag text-changed)."""
    out = []
    for code, name in sorted(ctx.secfile.items()):
        for i, line in enumerate(ctx.lines(pc.PAPERDIR / "sections" / name), 1):
            if not is_comment(line) and needle in line:
                out.append(("%s:%d" % (code, i), needle))
    if not out:
        if ctx.args.allow_changed_text:
            ctx.changed.add(fid)
        else:
            ctx.problem("%s: no section line holds %r" % (fid, needle))
    return out


# fig02 claims that are not plainly verified: key -> (severity, extra lines, issue, suggest, extra evidence).
# Each claim's own lines come from figures/data/fig02_counts.json (found_at), trimmed to whole words.
CLAIM_FLAGS = {
    "byte_for_byte_gate": (
        "must", [("00:13", "byte-verified watertight STLs"), ("01:19", "byte-verified watertight STLs"),
                 ("08:9", "byte-verified watertight STLs")],
        "No test or build step compares STL bytes or hashes. The STL gate (tests/test_cad.py, "
        "test_stls_are_what_the_source_builds) compares each stl/manifest.csv row with a fresh export: bounding box "
        "to 0.01 mm, volume to 1 mm³, mass to 0.1 g. \"Byte-for-byte\" and \"byte-verified\" are contradicted.",
        "Describe the gate as it is (each manifest row matches a fresh export: bounding box to 0.01 mm, volume to "
        "1 mm³, mass to 0.1 g), or add a hash comparison to glove1 first and cite it.",
        [NT(2, "no test compares bytes")]),
    "zero_byte_mismatches": (
        "must", [],
        "There is no byte comparison, so \"zero byte mismatches\" counts nothing.",
        "Drop \"zero byte mismatches\", or report the manifest-row comparison instead.",
        [NT(2, "no test compares bytes")]),
    "bit_for_bit_identical": (
        "info", [],
        "True with a qualification: the checker loads the committed stl/<shape>.stl files, the same files the "
        "manifest lists for printing; that a fresh export matches them is checked only to the manifest-row "
        "precision.",
        "Say that the checker loads the same committed STL files that are printed, rather than implying a "
        "bit-level comparison with fresh exports.",
        []),
    "passed_249": (
        "must", [],
        "The figure pipeline collected the suite (pytest --collect-only) and did not run it. R11 (3239eae) collects "
        "302 tests, so 249 passed plus the 10 strict-xfail items leaves 43 unaccounted for, and pytest.skip() calls "
        "can skip at most 4. Exactly one subset of the test files collects 249 + 10 = 259 at R11 and holds every "
        "xfail item (test_audit_20261207_cad, test_bom, test_cad, test_clash, test_docs), so 249 passed fits a run "
        "of that subset, not of the whole suite.",
        "State the scope of the run behind 249 passed (those five test files), or re-run the whole suite at "
        "3239eae and report its counts with the run log.",
        [N(2, "r11_tests_collected"), N(2, "r11_tests_unaccounted_by_249_passed_plus_holds"),
         N(2, "r11_max_runtime_skips"), N(2, "r11_file_subsets_matching_249_plus_holds"),
         NT(2, "Not drawn: 249 passed / 0 failures")]),
    "six_gates": (
        "should", [("09:102", "6/6 automated gates passing")],
        "The repository names no six gates: there is no CI workflow, and README and docs list none.",
        "Name the six gates with their commands, or say \"the repository test suite\".",
        [NT(2, "the tree names no six gates")]),
    "zero_failures": (
        "should", [("07:32", "10 xfailed, 0 failed"), ("07:36", "249 passed, 10 xfailed, 0 failed")],
        "No recorded run backs \"0 failures\"; the suite was collected, not run, for this check.",
        "Report failures only from a recorded run and cite its log, or drop the failure count.",
        []),
    "outward_circumscribed": (
        "should", [("01:20", "strictly lower-bound true B-Rep clearance")],
        "Only the servos, pushrods and hand capsules are circumscribed proxies; printed parts enter the scene as "
        "the committed STL meshes themselves, so \"outward-circumscribed\" and the strict lower bound on true B-Rep "
        "clearance apply to the proxies, not to the printed parts.",
        "Say \"circumscribed proxies for servos, pushrods and hand capsules; printed parts as their committed STL "
        "meshes\", and limit the lower-bound claim to the proxies.",
        [NT(2, "'outward-circumscribed' applies to the proxies")]),
    "two_disjoint_engines": (
        "info", [],
        "True with a qualification: no collision manager runs inside inter_finger_rod_gaps and no exact solver runs "
        "in pinch or clashes, but clashes and inter_finger_rod_gaps both also use closed-form segment and point "
        "gaps.",
        "Add that both paths also use closed-form segment and point gaps.",
        []),
    "uncovered_r11_minima": (
        "should", [],
        "Needs the review history: the multi-start constrained (1+1)-ES exists only in the R12 test suite "
        "(tests/test_clash.py:520 at 9564dd1; 3 starts per family there, 1 at R11), so the R11 suite did not "
        "uncover the R11 minima with it.",
        "Say which search found the R11 minima and where that run is recorded (review round or the R12 tests).",
        [N(2, "r11_es_starts_per_family"), N(2, "r12_es_starts_per_family"),
         G1("9564dd1:tests/test_clash.py:520", "multi-start constrained (1+1)-ES")]),
}


# The words of each recorded snippet that a flag quotes: the first phrase the snippet contains (else all of it).
CLAIM_FOCUS = {
    "byte_for_byte_gate": ["byte-for-byte STL manifest gating",
                           r"verified byte-for-byte against \texttt{stl/manifest.csv}"],
    "zero_byte_mismatches": ["zero byte mismatches"],
    "bit_for_bit_identical": ["bit-for-bit identical to the fabrication meshes"],
    "passed_249": [r"\num{249}~passed tests", r"249 pass, 10 \texttt{xfail}", "249 passed, 10 xfailed, 0 failed",
                   r"passes 249 tests (+10 \texttt{xfail})", r"249 passed / 10 strict \texttt{xfail}"],
    "six_gates": ["all six automated repository gates pass"],
    "zero_failures": [r"\num{0}~failures"],
    "outward_circumscribed": ["outward-circumscribed"],
    "two_disjoint_engines": ["Two disjoint proximity engines", r"\emph{two disjoint proximity engines}"],
    "uncovered_r11_minima": ["multi-start constrained $(1+1)$-ES that uncovered the R11 minima"],
}


def claim_flags(ctx, caption_at):
    """One flag per fig02 claim whose status is not plainly 'verified'."""
    out, flagged = [], set()
    cap_rel = resolve_at(ctx, caption_at)
    for key, c in ctx.claims.items():
        if c.get("status") == "verified":
            continue
        flagged.add(key)
        if key not in CLAIM_FLAGS:
            ctx.problem("fig02 claim %s (%s) has no flag text in CLAIM_FLAGS" % (key, c.get("status")))
            continue
        sev, extra, issue, suggest, evidence = CLAIM_FLAGS[key]
        found = c.get("found_at") or []
        where = []
        snips = [trimmed_snippet(ctx, fa)[0] for fa in found]
        for fa, snip in zip(found, snips):
            where.append((fa.get("at"), next((p for p in CLAIM_FOCUS.get(key, []) if p in snip), snip)))
        where = list(dict.fromkeys(where + list(extra)))
        for phrase in CLAIM_FOCUS.get(key, []):
            if not any(phrase in s for s in snips):
                ctx.problem("CLAIM_FOCUS phrase %r of fig02 claim %s is in none of its snippets" % (phrase, key))
        typ = "caption" if any(resolve_at(ctx, fa.get("at")) == cap_rel for fa in found) else "body"
        out.append(F("f02-" + key.replace("_", "-"), [2], typ, sev, where, issue, suggest, [CL(key)] + evidence))
    for key in sorted(set(CLAIM_FLAGS) - flagged):
        ctx.problem("CLAIM_FLAGS has text for fig02 claim %s, which is verified or gone; remove it" % key)
    return out


def build_flags(ctx, envs, figs):
    """Every open flag, unresolved: where = (line, quoted text) pairs, evidence = references."""
    cap = {num: "%s:%d" % (t[0], t[3]) for num, _, _, _, t in FIGS}
    inc = {num: "%s:%d" % (t[0], t[2]) for num, _, _, _, t in FIGS}
    flags = [
        F("f01-perspective", [1], "caption", "should", [(cap[1], "three-quarter dorsal-radial perspective")],
          "(a) and (b) are orthographic three-quarter views, not perspective; the plate specification allows only "
          "orthographic projection.",
          "Say \"orthographic three-quarter view\" for (a), and that (b) is orthographic too.",
          [PL(1, "camera.a.projection"), NT(1, "Orthographic three-quarter views in (a) and (b), not perspective")]),
        F("f01-render-inputs", [1], "caption", "should",
          [(cap[1], "rendered from posed watertight STLs and capsule models only")],
          "Besides posed STLs and capsules, the plate draws the servos as the checker's XL330-M077-T envelope boxes "
          "with a horn disc, omits the cuff in every panel and shows the rack cover in (c) only as a phantom "
          "outline.",
          "Say \"rendered from posed STLs, the checker's servo envelope boxes and capsule models; cuff omitted; "
          "rack cover drawn as a phantom outline in (c)\".",
          [NT(1, "Servos are the checker's XL330-M077-T envelope boxes"), NT(1, "The cuff is omitted in every panel"),
           N(1, "rack_cover_phantom")]),
        F("f01-breadth", [1], "caption", "must",
          [(cap[1], r"hand breadth \SI{84}{\milli\meter} M / \SI{93}{\milli\meter} L")],
          "(c) dimensions the capsule palm widths, 78 mm (M) and 86 mm (L). 84 mm and 93 mm are the nominal "
          "hand-breadth parameters, which (c) does not draw.",
          "Say \"palm width 78 mm M / 86 mm L (nominal hand breadth 84 / 93 mm)\", or re-dimension (c) to the "
          "breadth parameter.",
          [N(1, "palm_dimensions.M.width_mm"), N(1, "palm_dimensions.L.width_mm"), N(1, "breadth_parameter_mm"),
           NT(1, "The nominal breadth parameters are 84 mm and 93 mm")]),
        F("f01-deck", [1], "caption", "must", [(cap[1], r"deck $\approx \SI{60}{\milli\meter}$ above the dorsum")],
          "The deck plate top is 6 mm above the dorsum. About 60 mm (60.5 mm) is the rack-cover top, and the plate "
          "calls that height out in (b); (c) carries no heights.",
          "Say \"deck top 6 mm and rack-cover top 60.5 mm above the dorsum\", and move the height to the (b) "
          "description.",
          [N(1, "heights_above_dorsum_mm.deck_top"), N(1, "heights_above_dorsum_mm.rack_cover_top"),
           NT(1, "Deck plate top is 6 mm above the dorsum"), NT(1, "the rack-cover top height is called out in (b)")]),
        F("f01-link-lengths", [1], "caption", "should",
          [(cap[1], r"\texttt{LINK1} \SI{72}{\milli\meter}, \texttt{LINK2} \SI{66}{\milli\meter}")],
          "The two lengths are dimensioned in (d), the exploded arm, not in (c): link1 is 72 mm pin to pin and "
          "link2 66 mm pin to ball centre, labelled as true lengths on the oblique view.",
          "Move the lengths to the (d) description and say what they measure (pin to pin; pin to ball centre).",
          [N(1, "arm_lengths_mm.link1_pin_to_pin"), N(1, "arm_lengths_mm.link2_pin_to_ball"),
           NT(1, "link1 and link2 lengths are labelled as true lengths on the oblique exploded view")]),
        F("f01-exploded-arm", [1], "caption", "info", [(cap[1], "(d)~Exploded view of one overhead finger arm")],
          "(d) is an exploded side view of the middle-finger arm at HAND_HOME, not an overhead view.",
          "Say \"(d) Exploded side view of the middle-finger arm at HAND_HOME\".",
          [NT(1, "is an exploded side view of the middle finger arm at HAND_HOME")]),
        F("f01-colour-semantics", [1], "caption", "must", [(cap[1], "Colour semantics shared across all figures")],
          "The plate follows its plate-tone assignment, not this palette: pale blue for the R12 outboard-stepped "
          "index and ring link1/link2, metal tone for the XL330 servo envelopes, neutral for every other printed "
          "part, pushrod and ball link, and a 0.5 pt slate ghost silhouette for the capsule hand. It has no "
          "vermilion bodies, blue riders, orange outlines or translucent grey; vermilion marks the +X axis of the "
          "triad. The other figures use their own encodings, so the semantics are not shared across all figures.",
          "Replace the colour sentence with the plate's assignment (subject, metal, neutral, ghost) and drop "
          "\"shared across all figures\".",
          [PL(1, "tones.assignment"), PL(1, "tones.ramps.subject"), SC(1, 'AXIS_HEX = {"x": pc.PAL["vermilion"]')]),
        F("f01-render-wording", [1], "caption", "should", [(cap[1], "CAD render of the design")],
          "The series wording for a plate is a digital render that is not a photograph; the plate record says so.",
          "Say \"digital render of the committed CAD (provisional R12); not a photograph\".",
          [PL(1, "honesty"), NT(1, "Digital render of the glove1 R12 CAD")]),
        F("f01-inset", [1], "caption", "should",
          [(cap[1], "circular inset magnifies the index elbow and middle phalanx with the closest-approach segment")],
          "The inset is a distal view at 3.5×. Its segment is the R12 python-fcl closest approach between "
          "index_link2 and middle_middle at the L_F1_min pose, 6.5928 mm (exact 6.6123 mm), labelled 6.6 mm; the "
          "same pose gives 1.9938 mm at R11.",
          "Say \"circular inset: distal view at 3.5×; the segment is the R12 closest approach (6.6 mm; 1.99 mm at "
          "R11)\".",
          [N(1, "inset.magnification"), N(1, "inset.label"), N(1, "witness.bodies"), N(1, "witness.d_links_fcl_mm"),
           N(1, "witness.d_links_exact_mm"), N(1, "witness.r11_d_links_fcl_mm"), N(1, "witness_key"),
           NT(1, "Inset (b): distal view at 3.5x")]),
    ]
    flags += claim_flags(ctx, cap[2])
    flags += [
        F("f02-fista-sat", [2], "caption", "info", [(cap[2], "FISTA/SAT cylinder solvers")],
          "\"SAT\" is not spelled out. The checker and the figure name the solvers primal-dual, L-BFGS-B, "
          "adaptive-restart FISTA and separating axis.",
          "Write \"separating-axis (SAT)\" once, or use the figure's wording.",
          [G1("3239eae:cad/check.py:269", "adaptive-restart FISTA"), G1("3239eae:cad/check.py:371", "separating-axis"),
           G1("3239eae:cad/check.py:323", "L-BFGS-B"), SC(2, "FISTA, separating axis")]),
        F("f02-holds", [2], "caption", "info",
          [(cap[2], "ten open holds sit beside the gate as strict expected failures")],
          "The ten holds are 10 collected strict-xfail items from 8 decorated tests at R11; the figure's hold box "
          "gives both counts.",
          "Say \"ten open holds (10 strict-xfail items from 8 tests)\" so that the count matches what pytest "
          "reports.",
          [CL("ten_strict_xfail"), N(2, "r11_strict_xfail_items"), N(2, "r11_strict_xfail_tests"),
           NT(2, "10 open holds = 10 strict-xfail items")]),
        F("f02-rubric-tikz", [2], "rubric", "info", [(inc[2], "figures/fig_cad_verification_pipeline_and_oracles")],
          "The rubric asks for diagrams in TikZ in the house styles (or renders of repository geometry); this "
          "diagram is drawn in matplotlib with the house fonts, palette and line weights so that the paper includes "
          "a PDF.",
          "Accept the matplotlib PDF as a house-style exception, or redraw the diagram in TikZ.",
          [DS("visual_rubric.md:213", "Diagrams are TikZ in the house styles, or renders of repository geometry"),
           NT(2, "Diagram drawn in matplotlib so the paper includes a PDF")]),
        F("f02-exclusively-inside", [2], "caption", "info",
          [(cap[2], r"exclusively inside \texttt{inter\_finger\_rod\_gaps()}"),
           ("04:42", r"\emph{exclusively inside \texttt{Scene.inter\_finger\_rod\_gaps()}}")],
          "Inside cad/check.py the exact solvers are called only from Scene.inter_finger_rod_gaps, but the tests "
          "also call them directly as unit tests.",
          "Say \"in the checker, only inside Scene.inter_finger_rod_gaps() (unit tests also call them directly)\".",
          [CL("exclusively_inside_rod_gaps"), NT(2, "tests also call them directly as unit tests")]),
        F("f03-panels", [3], "caption", "should", [(cap[3], "Admissible slice for an outer finger")],
          "The figure has two panels, (a) the admissible slice and (b) the boxed region of (a) with the R11 "
          "clearances; the caption describes one panel.",
          "Add \"(a) ... (b) boxed region of (a): witness clearances at R11\" to the caption.",
          [SC(3, "boxed region of a; clearances at R11 (%s)")]),
        F("f03-r10-corner", [3], "caption", "should",
          [(cap[3], r"R10 corner $(\ang{90},\ang{0})$ at \SI{1.567}{\milli\meter}")],
          "Two R10 corner witnesses sit at (90°, 0°): the ring corner at 1.567 mm and the index corner at 1.801 mm. "
          "One half-filled star marks both; the caption names only the ring value.",
          "Say \"R10 corners at (90°, 0°): 1.567 mm (ring) and 1.801 mm (index), half-filled star\".",
          [N(3, "witnesses.r10_M_F4_es.value_mm"), N(3, "witnesses.r10_M_F1_es.value_mm"),
           NT(3, "a half-filled star marks both")]),
        F("f03-witness-values", [3], "caption", "info", [(cap[3], "Stars mark every recorded witness")],
          "The star values are python-fcl check distances. For M_F1_min this pipeline recomputes 0.6453 mm at the "
          "recorded q (exact solver 0.6570 mm) and prints the recorded 0.6452 mm. The 1.81 mm ring-barrel witness "
          "is for the untilted R10/R11 barrel, before the R12 +8° tip tilt.",
          "Add \"values are python-fcl check distances; the barrel witness is for the untilted barrel\".",
          [NT(3, "Witness values are the FCL check distance d_links"),
           NT(3, "this pipeline recomputes 0.6453 mm at the recorded q"), N(3, "witnesses.r11_M_F1_min.value_mm"),
           N(3, "witnesses.r11_M_F1_min.printed_mm"), N(3, "witnesses.r12_M_F4_barrel.value_mm")]),
        F("f04-cross-sections", [4], "caption", "should", [(cap[4], r"Arm-local $X$--$Y$ cross-sections")],
          "The panels are lane schematics: each bar is the arm-local X range of a planar section of the revision's "
          "STL, and vertical position only separates the parts; it is not the Y coordinate.",
          "Say \"arm-local X intervals of the elbow- and coupler-stack plates (schematic lanes; vertical position "
          "is not Y)\".",
          [NT(4, "vertical position separates parts and is not the Y coordinate"),
           NT(4, "Each bar is the X range of a planar section")]),
        F("f04-dowels", [4], "caption", "should",
          [(cap[4], r"vertical lines denote $\varnothing\SI{3}{\milli\meter}$ stainless dowels and stack lengths")],
          "The dowels are metal-tone bars drawn centred in the measured stack, and the vertical lines mark the stack "
          "faces.",
          "Say \"metal-tone bars show the 3 mm stainless dowels (centred in the stack); vertical lines mark the "
          "stack faces\".",
          [NT(4, "here dowels are metal-tone bars and the vertical lines mark stack faces"),
           NT(4, "Dowels are drawn centred in the measured stack")]),
        F("f04-r10-stack", [4], "caption", "must",
          [(cap[4], r"total R10 stack width to be measured directly from \texttt{f1538f1}")],
          "The R10 stacks are measured from the f1538f1 STLs: the elbow stack is 8.5 mm (docs/assembly.md at "
          "f1538f1 specifies a 9 mm dowel, 0.5 mm longer than the stack) and the coupler stack 5.5 mm with a 5 mm "
          "dowel. The caption still says the width is to be measured.",
          "Replace the placeholder with \"R10 elbow stack 8.5 mm / 9 mm dowel; coupler stack 5.5 mm / 5 mm "
          "dowel\".",
          [N(4, "r10_index_elbow_stack_mm"), N(4, "r10_index_elbow_dowel_mm"), N(4, "r10_index_coupler_stack_mm"),
           N(4, "r10_index_coupler_dowel_mm"), N(4, "r10_elbow_dowel_minus_stack_mm"),
           G1("f1538f1:docs/assembly.md:60", "9 mm (3x elbow)"),
           G1("f1538f1:docs/assembly.md:76", "seated inside the 5.5 mm stack"),
           NT(4, "R10 elbow: docs/assembly.md specifies a 9 mm dowel")]),
        F("f04-colour", [4], "caption", "should", [(cap[4], "(bluish-green outlines)")],
          "The R12 outlines use the house green #1F8A6C, which Fig. 7's caption calls green.",
          "Say \"green outlines\".",
          [NT(4, "the R12 outlines use the house green #1F8A6C"), DS("tk_plot_style.py:95", '"green": "#1F8A6C",'),
           PP(cap[7], "Open green circles")]),
        F("f04-body-r10", [4], "body", "must",
          [("05:21", r"The exact total R10 stack width and \texttt{link2}/coupler intervals remain to be read "
                     r"directly from commit")],
          "The R10 intervals are measured from the f1538f1 STLs and are the same for all three fingers (arm-local "
          "X, mm): link1 distal [1.75, 4.25], link2 hub [-4.25, 1.25], link2 blade [-1.25, 1.25], link2 arm and "
          "link2 at the coupler pin [-4.25, -1.75], coupler [-1.25, 1.25]; elbow stack 8.5 mm, coupler stack "
          "5.5 mm.",
          "Replace the parenthesis with the measured R10 intervals and stack widths, citing f1538f1.",
          [DV("r10_lane_intervals_mm"), N(4, "r10_index_elbow_stack_mm"), N(4, "r10_index_coupler_stack_mm")]),
        F("f05-grey-cells", [5], "caption", "must", [(cap[5], "grey cells admit no feasible middle placement")],
          "The figure draws two grey statuses and the caption names one. Grey cells have no feasible middle "
          "placement (Size M F1 84, M F4 73, L F1 114, L F4 99 cells, the same at R11 and R12); dark grey cells are "
          "infeasible because a strapped rider passes through a digit (15 cells in Size M F4).",
          "Add \"dark grey cells: a strapped rider passes through a digit (posture infeasible)\".",
          [DV("fig05_status_counts"), NT(5, "Dark grey cells")]),
        F("f05-colour-scale", [5], "caption", "should",
          [(cap[5], r"\num{2.0}--\SI{6.0}{\milli\meter} fills the upper half")],
          "Values above 6.0 mm are clipped to the top colour of the scale.",
          "Add \"values above 6.0 mm take the top colour\".",
          [N(5, "colour_scale.clip_above_mm"), NT(5, "The colour scale follows the caption")]),
        F("f05-triangles", [5], "caption", "should",
          [(cap[5], "triangles mark panel argmins re-certified by exact solvers")],
          "The triangles are refined panel minima (projected Nelder-Mead from the five lowest cells), re-certified "
          "with the exact solver; each panel prints its FCL value. In the R11 panels they sit a few thousandths of a "
          "millimetre below the recorded witnesses (M F1 0.6440 vs 0.6452 mm; M F4 0.5593 vs 0.5618 mm), a facet "
          "effect of the circumscribed meshes.",
          "Say \"triangles: refined panel minima (FCL value printed in each panel), re-certified by the exact "
          "solver\".",
          [NT(5, "Triangles: refined panel minimum"), N(5, _P5 % ("r11", "M_F1")), N(5, _P5 % ("r11", "M_F4")),
           N(5, "panels.r11_M_F1_pip100_nbmcp-10_nbpip0.refined_min.d_links_exact")]),
        F("f05-stars", [5], "caption", "should", [(cap[5], "Stars mark recorded off-grid witnesses")],
          "M_F4_simple (50°, 6.0°; 1.24 mm) is not drawn: it holds the index finger at HAND_HOME and the middle "
          "abduction at -0.5°, so it is not a cell of this slice (the R11 slice value at its MCP and abduction is "
          "0.917 mm). In the R12 columns the stars print the recomputed R12 FCL value at the same q.",
          "Say \"stars: recorded R11 witnesses at their q (R12 columns print the R12 value at the same q); "
          "M_F4_simple is off this slice (Fig. 3)\".",
          [NT(5, "M_F4_simple (50 deg, 6.0 deg; 1.24 mm) is not drawn"),
           NT(5, "R11 panels print the value given in the paper, R12 panels the recomputed FCL value")]),
        F("f06-arm-colour", [6], "caption", "must",
          [(cap[6], "the flexing arm is shown in vermillion and all other bodies are desaturated")],
          "The flexing arm is drawn in the neutral plate ramp, not vermilion, because vermilion is the < 2 mm end "
          "of the colour scale. The other hand capsules and the palm are ghost outlines; the middle arm, saddles, "
          "servos, cuff and deck are left out so that they cannot hide the colour field.",
          "Say \"the flexing arm is neutral grey; the other hand capsules and the palm are ghost outlines; the "
          "middle arm, saddles, servos, cuff and deck are omitted\".",
          [NT(6, "The flexing arm is drawn in the neutral plate ramp, not vermilion"), PL(6, "tones.assignment")]),
        F("f06-segments", [6], "caption", "must",
          [(cap[6], "Black segments mark the exact closest approach between the check meshes")],
          "The segments join the python-fcl closest points between the check meshes (0.562, 0.645 and 1.994 mm at "
          "R11), not the exact closest approach; the exact capsule distances are 0.5683, 0.6570 and 2.0238 mm. The "
          "caption's 0.5618, 0.6452 and 1.9938 mm are the recorded python-fcl witness values.",
          "Say \"Black segments join the python-fcl closest points between the check meshes (R11: 0.562, 0.645, "
          "1.994 mm; exact 0.568, 0.657, 2.024 mm)\".",
          [N(6, "panels.M_F4_min.r11.fcl_mm"), N(6, "panels.M_F1_min.r11.fcl_mm"), N(6, "panels.L_F1_min.r11.fcl_mm"),
           N(6, "panels.M_F4_min.r11.exact_mm"), N(6, "panels.M_F1_min.r11.exact_mm"),
           N(6, "panels.L_F1_min.r11.exact_mm"), NT(6, "The black segment joins the python-fcl closest points")]),
        F("f06-isoline", [6], "caption", "should", [(cap[6], "piecewise-linear colour scale")],
          "The renders carry a dashed 2.0 mm isoline that the caption does not mention; R11 L_F1_min has none "
          "because its visible field minimum is 2.069 mm. The field is an unsigned distance, so there is no zero "
          "isoline.",
          "Add \"dashed line: 2.0 mm isoline (absent at R11 L_F1_min, visible minimum 2.07 mm)\".",
          [NT(6, "The dashed isoline is 2.0 mm"), N(6, "panels.L_F1_min.r11.visible_field_mm"),
           N(6, "panels.L_F1_min.r11.isoline_pieces"), NT(6, "All values are positive, so there is no zero isoline")]),
        F("f06-honesty", [6], "caption", "should",
          [(cap[6], r"\emph{Hardware honesty:} CAD simulation on capsule hand models"),
           (cap[6], "Each column fixes one camera and one exact joint vector $q$")],
          "The panels are digital renders, not photographs, and each is a detail crop at 24 model mm per inch, so "
          "one 10 mm scale bar applies to all six.",
          "Use the plate wording \"digital render ...; not a photograph\" and add \"detail crops at one scale "
          "(10 mm bar)\".",
          [PL(6, "honesty"), N(6, "view.mm_per_in"), N(6, "scale_bar.mm"),
           NT(6, "Each render is a detail crop at 24 model mm per inch")]),
        F("f06-press-deeply", [6], "body", "must", [("06:33", "press deeply into the dorsal-lateral flank")],
          "Every witness clearance is positive (python-fcl 0.562 and 0.645 mm for the Size M witnesses at R11): the "
          "hubs come close to the flank but do not enter it.",
          "Say \"come within 0.56 to 0.65 mm of the dorsal-lateral flank\" (or similar).",
          [N(6, "panels.M_F4_min.r11.fcl_mm"), N(6, "panels.M_F1_min.r11.fcl_mm"),
           NT(6, "All values are positive, so there is no zero isoline")]),
        F("f06-step-body", [6], "body", "must", [("06:33", r"stepping \texttt{link1\_ring} \SI{-4.5}{\milli\meter}")],
          "-4.5 mm (ring) and +3.0 mm (index) are the R12 steps from the unstepped R10 links. Against R11, which "
          "this figure compares, the ring links move -3.0 mm and the index links +4.5 mm (measured STL sections).",
          "Say \"relative to R11, the ring links step -3.0 mm and the index links +4.5 mm (from R10: -4.5 / "
          "+3.0 mm)\".",
          [DV("link_x_steps_mm")]),
        F("f07-r12-markers", [7], "caption", "must",
          [(cap[7], r"Open green circles: provisional R12 (\texttt{9564dd1}, hatched/open until review converges)")],
          "The R12 markers are open green circles (links and barrels) and open green triangles (all-arm, including "
          "the fixed saddle ball); nothing is hatched.",
          "Say \"Open green markers: provisional R12 (9564dd1); circle = links and barrels, triangle = all-arm\" "
          "and drop \"hatched\".",
          [NT(7, "Open circle = links and barrels; open triangle = all-arm"), SX(7, "hatch")]),
        F("f07-unmeasured", [7], "caption", "should",
          [(cap[7], "Unmeasured cells are left open without interpolation")],
          "\"Left open\" reads like the open R12 markers. 8 of the 32 family, size and revision-state cells have no "
          "stated value and are simply empty; the data file lists them.",
          "Say \"8 of 32 cells have no stated value and are left empty (no interpolation)\".",
          [N(7, "empty_cells"), DA("fig07_minima.json", "empty_cells"), NT(7, "8 of 32 cells")]),
        F("f08-a-scope", [8], "caption", "should",
          [(cap[8], "testing whether the outboard shift lowers clearance anywhere inside")],
          "(a) covers the four fixed-PIP slices of Fig. 5, not all of the admissible domain. On them the smallest "
          "difference is -3e-15 mm (floating-point noise), so the step lowers d_links nowhere in those slices.",
          "Say \"anywhere on the four slices of Fig. 5 (smallest difference -3e-15 mm, i.e. nowhere)\".",
          [N(8, "a.M_F1.min"), N(8, "a.M_F4.min"), N(8, "a.L_F1.min"), N(8, "a.L_F4.min"),
           N(8, "a.M_F1.n_below_minus_1um"), NT(8, "the outboard step lowers d_links nowhere in the four slices")]),
        F("f08-b-binding", [8], "caption", "should",
          [(cap[8], "is the binding slice"), ("09:44", "universally binding")],
          "At R11 PIP 100° binds for both families. At R12 the F1 minimum at PIP 80° (2.913 mm) is 0.008 mm below "
          "PIP 100° (2.921 mm), so PIP 100° is not universally binding at R12.",
          "Report the outcome: \"PIP 100° binds at R11; at R12, F1 binds at PIP 80° by 0.008 mm\".",
          [N(8, "b.binding.r11_F1.binding_pip"), N(8, "b.binding.r11_F4.binding_pip"),
           N(8, "b.binding.r12_F1.binding_pip"), N(8, "b.binding.r12_F1.minima_fcl.80"),
           N(8, "b.binding.r12_F1.minima_fcl.100"), NT(8, "PIP 100 is not universally binding at R12")]),
        F("f08-b-tags", [8], "caption", "should", [(cap[8], "(b)~Size~M before/after maps")],
          "Each (b) panel prints its refined panel minimum (FCL) in a corner, and at R12 the F4 minimum sits at the "
          "plateau corner (90°, 0°) for every PIP; the caption does not say what the corner values are.",
          "Add \"corner values: refined panel minima (FCL)\".",
          [NT(8, "Corner values are the refined panel minima (FCL)"), N(8, "b.binding.r12_F4.minima_fcl")]),
        F("f08-c-step", [8], "caption", "must",
          [(cap[8], r"stepping the ring arm \SI{-4.5}{\milli\meter} outboard toward the pinky"),
           ("09:44", r"\SI{-4.5}{\milli\meter} outboard ring shift")],
          "(c) compares R12 with R11, and relative to R11 the ring links step -3.0 mm; -4.5 mm is the step from "
          "R10.",
          "Say \"stepping the ring arm a further -3.0 mm (-4.5 mm from R10) toward the pinky\".",
          [DV("link_x_steps_mm")]),
        F("f08-d-panels", [8], "caption", "must",
          [(cap[8], r"for middle MCP $\in \{\ang{0}, \ang{20}\}$ plus middle PIP \ang{30}"),
           ("06:67", "3.2489 / 2.9874"),
           ("06:49", r"All distances are conservative \texttt{python-fcl} minima unless marked exact")],
          "The (d) panel minima (FCL) are 3.042 mm (middle MCP 0°, PIP 20°), 3.647 mm (MCP 20°, PIP 20°) and "
          "2.944 mm (MCP 0°, PIP 30°). The first and third lie 0.206 and 0.043 mm below the witness values 3.2489 "
          "and 2.9874 mm, which the R12 table row (06_results.tex:67) lists under a caption that calls its values "
          "minima (06_results.tex:49). All stay above the 2.50 mm links floor.",
          "Report the posture minima (3.04 / 2.94 mm at middle PIP 20° / 30°) next to the witnesses, or call the "
          "witness values points, not minima.",
          [N(8, _D8 % "nbmcp+0_nbpip20"), N(8, _D8 % "nbmcp+20_nbpip20"), N(8, _D8 % "nbmcp+0_nbpip30"),
           N(8, "d.r12_M_F4_pip100_nbmcp+0_nbpip20.marker.d_links_fcl_r12"),
           N(8, "d.r12_M_F4_pip100_nbmcp+0_nbpip30.marker.d_links_fcl_r12"),
           DV("fig08_witness_minus_posture_minimum_mm"), N(8, "links_floor_mm.M")]),
        F("f09-points", [9], "caption", "should", [(cap[9], "Points show R11 continuation measurements")],
          "The paper does not say at which thumb_ip the R11 points were taken. The R11 review records them at "
          "thumb_ip 80°, so the figure draws them on the 80° series only; there is no R11 point for 83°.",
          "Say \"Points show R11 continuation measurements at θ_thumb,ip = 80°\".",
          [N(9, "r11_thumb_ip_deg"), NT(9, "They are therefore thumb_ip 80 deg values")]),
        F("f09-ticks", [9], "caption", "should", [(cap[9], "ticks mark R12 multi-joint onset bounds")],
          "The R12 bounds are triangles hanging below the level they bound (open: thumb_ip 80°, filled: 83°), not "
          "ticks.",
          "Say \"triangles mark R12 multi-joint onset bounds (open: IP 80°, filled: IP 83°)\".",
          [N(9, "r12_onset_bound_thumb_mcp_deg"), NT(9, "Open = thumb_ip 80 deg, filled = thumb_ip 83 deg")]),
        F("f09-y-label", [9], "caption", "info", [(cap[9], "Minimum signed distance")],
          "The axis label reads \"signed clearance (mm)\".",
          "Use one term in the caption and on the axis.",
          [SC(9, 'axm.set_ylabel("signed clearance (mm)")')]),
        F("f09-x-range", [9], "caption", "should",
          [(cap[9], r"$\theta_{\text{thumb,mcp}} \in [\ang{55}, \ang{67}]$")],
          "55° to 67° is the plotted window, not a joint range: the firmware box keeps thumb_mcp in range to "
          "131.45° (M) and 141.70° (L) with the other joints at HAND_HOME, so the margin band continues past 67° "
          "(arrow).",
          "Say \"plotted for θ_thumb,mcp from 55° to 67°; the firmware margin extends beyond (to 131°/142° at "
          "HAND_HOME)\".",
          [N(9, "x_range_deg"), N(9, "firmware_box_thumb_mcp_last_in_box_deg.M.hand_home_last_in_box_deg"),
           N(9, "firmware_box_thumb_mcp_last_in_box_deg.L.hand_home_last_in_box_deg"),
           NT(9, "So the band continues past the plotted 67 deg (arrow)")]),
        F("f09-floors", [9], "caption", "info",
          [(cap[9], r"pinned floors (\SI{2.40}{\milli\meter} / \SI{2.60}{\milli\meter})")],
          "The floors lie 0.019 and 0.022 mm below the ridge minima (under 1 pt at this scale), so the figure draws "
          "them across the firmware margin only, as reference levels.",
          "Add \"(drawn across the firmware margin)\".",
          [N(9, "floor_mm"), N(9, "ridge_min_mm"),
           G1("9564dd1:cad/parameters.py:260", 'PINCH_MIN_CLEARANCE_MM = {"M": 2.40, "L": 2.60}'),
           NT(9, "so they are drawn across the firmware margin only")]),
        F("f09-citation", [9], "body", "should", [("09:56", r"tests/test\_clash.py:1268--1280")],
          "The eight R12 witnesses span tests/test_clash.py:1268-1285 at 9564dd1; the Size L thumb_ip 83° witnesses "
          "are on lines 1282-1285.",
          "Cite tests/test\\_clash.py:1268--1285.",
          [G1("9564dd1:tests/test_clash.py:1282-1285", '"thumb_mcp": 61.0, "thumb_ip": 83.0'),
           NT(9, "the Size L thumb_ip 83 deg witnesses are on lines 1282-1285")]),
        F("f10-score-axis", [10], "caption", "should", [(cap[10], "Per-reviewer scores (0--10) by round")],
          "Panel (a) shows 4.5 to 10 of the 0 to 10 scale; no R1 to R11 score is below 6.",
          "Say \"scores on the 0 to 10 scale (axis from 4.5)\".",
          [DV("fig10_min_score"), NT(10, "Panel a shows 4.5-10 of the 0-10 score scale")]),
        F("f10-nul", [10], "caption", "should", [(cap[10], "after stripping NUL bytes")],
          "The frozen audit snapshot and both extracts hold 0 NUL bytes, so stripping changes nothing.",
          "Drop \"after stripping NUL bytes\", or say that the table held none.",
          [N(10, "nul_bytes"), NT(10, "so stripping changes nothing")]),
        F("f10-counts", [10], "caption", "info",
          [(cap[10], "Stacked critical and major finding counts across reviewers per round")],
          "Minor findings and improvements are in the data file but not plotted.",
          "Add \"(minor findings not shown)\".",
          [N(10, "critical_major_sums"),
           NT(10, "Minor findings and improvements are in the data file but not plotted")]),
        F("f10-pseudonyms", [10], "data", "info", [(cap[10], "reviewers anonymized as A, B, and C")],
          "No reviewer identity and no letter key is written to the figure, its sidecar or its data; the freeze "
          "record stores only a SHA-256 of the seat mapping.",
          "Nothing to change in the caption; keep the mapping out of any supplementary files.",
          [NT(10, "No reviewer identity and no letter key is written"),
           DA("council_scores_freeze.json", "seat_mapping_sha256")]),
    ]
    flagged = [n for n in sorted(envs) if n in figs and include_flag(envs[n]["include"], figs[n]["width_class"] or "wide")]
    if flagged:
        widths = sorted({str(envs[n]["include"]["width"]) for n in flagged})
        if widths != ["\\textwidth"]:
            ctx.problem("g-include-width: the flagged includes use width %s; the flag text says \\textwidth" % widths)
        flags.append(F(
            "g-include-width", flagged, "include", "must",
            [("%s:%d" % (envs[n]["file"], envs[n]["include_line"]), envs[n]["include"]["text"]) for n in flagged],
            "These 6.5 in figures are included at width=\\textwidth, which tk_series.sty sets to 4.6 in, so they "
            "print at 71%: 7 to 8 pt labels come out at 4.95 to 5.66 pt, below the rubric's 7 to 8 pt.",
            "Include each with \\tkwidegraphic{figures/<stem>.pdf} (tk_series.sty), which centres it at "
            "\\tkwidewidth = \\textwidth + 2 × 0.95 in = 6.5 in.",
            [DS("tk_series.sty:366", "textwidth=4.6in,hcentering,%"), DS("tk_series.sty:373", r"\setlength\tkoutset{0.95in}"),
             DS("tk_series.sty:375", r"\setlength\tkwidewidth{\dimexpr\textwidth+2\tkoutset\relax}"),
             DS("tk_series.sty:681", r"\newcommand\tkwidegraphic[2][]{\tkwide{\includegraphics[width=\tkwidewidth,#1]{#2}}}"),
             DS("visual_rubric.md:195", "Inter at 7 to 8 pt"), DV("include_scale")]))
    pinky = sorted(scanned(ctx, "g-pinky-bounds", "19.50") + scanned(ctx, "g-pinky-bounds", "21.29"),
                   key=lambda w: (w[0].split(":")[0], int(w[0].split(":")[1]), w[1]))
    flags += [
        F("g-pinky-bounds", [8], "data", "must", pinky,
          "Over an admissible grid, the recomputed R11 ring-arm-to-pinky minima are 19.04 mm (M) and 19.87 mm (L) "
          "python-fcl (exact 19.06 / 19.88 mm), 0.46 and 1.42 mm below the stated bounds of 19.50 and 21.29 mm. A "
          "grid minimum can only overestimate the true minimum over the same set, so the stated bounds do not hold "
          "for this model.",
          "Report the recomputed grid minima (19.04 mm M / 19.87 mm L at R11; a refined search can only lower them) "
          "instead of the bounds, or cite the computation behind 19.50 / 21.29 mm.",
          [N(8, "c.M.r11_min_links_fcl"), N(8, "c.L.r11_min_links_fcl"), N(8, "c.M.r11_min_links_exact"),
           N(8, "c.L.r11_min_links_exact"), N(8, "c.M.r11_below_stated_by_mm"), N(8, "c.L.r11_below_stated_by_mm"),
           NT(8, "are below the R11 bounds stated in the text")]),
        F("g-metric-labels", [3, 6, 7, 8], "body", "must",
          [("05:42", "Exact / 4-dec"), ("05:49", r"0.56 & \textbf{0.5618}"), ("05:50", r"0.65 & \textbf{0.6452}"),
           ("05:51", r"1.99 & \textbf{1.9938}"), ("09:21", "FCL / Exact"), ("09:27", "0.56 / 0.5618"),
           ("09:28", "0.65 / 0.6452"), ("09:29", "1.99 / 1.9938"), ("09:30", r"3.2489\textsuperscript{$\dagger$}"),
           ("09:31", r"--- / 2.9874\textsuperscript{$\dagger$}")],
          "0.5618, 0.6452 and 1.9938 mm are python-fcl check distances (the exact solver gives 0.5683, 0.6570 and "
          "2.0238 mm), yet the witness table heads their column \"Exact / 4-dec\" (05:42) and the appendix table "
          "puts them in the Exact position of its \"FCL / Exact\" column (09:21), while the results table says "
          "values are python-fcl unless marked exact (06:49). Likewise 3.2489 and 2.9874 mm are R12 python-fcl "
          "values (exact 3.2781 and 3.0123 mm) in the Exact position at 09:30 and 09:31.",
          "Label these values python-fcl and put the exact values in the exact column (0.5683 / 0.6570 / 2.0238; "
          "3.2781 / 3.0123 mm).",
          [N(6, "panels.M_F4_min.r11.fcl_mm"), N(6, "panels.M_F4_min.r11.exact_mm"), N(6, "panels.M_F1_min.r11.fcl_mm"),
           N(6, "panels.M_F1_min.r11.exact_mm"), N(6, "panels.L_F1_min.r11.fcl_mm"), N(6, "panels.L_F1_min.r11.exact_mm"),
           N(8, "d.r12_M_F4_pip100_nbmcp+0_nbpip20.marker.d_links_exact_r12"),
           N(8, "d.r12_M_F4_pip100_nbmcp+0_nbpip30.marker.d_links_exact_r12"),
           NT(3, "Witness values are the FCL check distance d_links"),
           NT(7, "The R11 boundary values 0.6452, 0.5618 and 1.9938 mm are the 4-decimal values")]),
        F("g-steps-relative", [4], "body", "should",
          [("00:13", r"index \SI{+3.0}{\milli\meter}, ring \SI{-4.5}{\milli\meter}"),
           ("01:22", r"asymmetric outboard step of \SI{+3.0}{\milli\meter} on index and \SI{-4.5}{\milli\meter}"),
           ("05:68", r"\texttt{link1\_index} steps \SI{+3.0}{\milli\meter} outboard"),
           ("05:69", r"\texttt{link1\_ring} steps \SI{-4.5}{\milli\meter} outboard"),
           ("05:85", r"idx \SI{+3.0}{\milli\meter}, rng \SI{-4.5}{\milli\meter}"),
           ("08:13", r"index \SI{+3.0}{\milli\meter}, ring \SI{-4.5}{\milli\meter}")],
          "+3.0 mm (index) and -4.5 mm (ring) are measured from the unstepped R10 links. The paper compares R12 with "
          "R11, and relative to R11 the steps are +4.5 mm and -3.0 mm; the middle links are unchanged from R11 "
          "(-1.5 mm from R10).",
          "Say \"relative to the unstepped R10 links\" wherever +3.0 / -4.5 mm appear, or give the R11-relative "
          "+4.5 / -3.0 mm.",
          [DV("link_centres_mm"), DV("link_x_steps_mm")]),
        F("g-value-0-6452", [3, 5, 6, 7], "body", "info", scanned(ctx, "g-value-0-6452", "0.6452"),
          "The recorded M_F1_min value 0.6452 mm recomputes as 0.6453 mm (python-fcl 0.645304 mm) at the recorded "
          "q, and the Fig. 5 panel refinement finds 0.6440 mm nearby; the figures print the recorded 0.6452 mm.",
          "Keep 0.6452 mm as the recorded value, or say once that recomputation gives 0.6453 mm (python-fcl) at the "
          "recorded q.",
          [N(3, "witnesses.r11_M_F1_min.value_mm"), N(6, "panels.M_F1_min.r11.fcl_mm"), N(5, _P5 % ("r11", "M_F1")),
           NT(3, "this pipeline recomputes 0.6453 mm at the recorded q")]),
        F("g-vermilion-spelling", [1, 6, 7], "caption", "should", scanned(ctx, "g-vermilion-spelling", "vermillion"),
          "The house palette and the figure records spell the colour vermilion.",
          "Spell it \"vermilion\".",
          [DS("tk_plot_style.py:94", '"vermilion": "#C4572A",')]),
        F("g-rerender", ctx.derived.get("figures_rendered_at_r12") or [], "rerender", "info", [],
          "These figures show the provisional R12 commit 9564dd1. The latest verified glove1 state is 5b4fff2 on "
          "audit20261207/glove1-cad-docs-r16.",
          "Once review converges, re-run the figure scripts at the converged commit (update p11common.COMMITS and "
          "the revision trees), then rebuild this manifest and re-run the audit.",
          [DV("figures_rendered_at_r12"), DV("latest_verified")]),
    ]
    return flags


def finalize_flags(ctx, flags):
    """Resolve every flag's lines and evidence; check ids, types, severities and figure numbers."""
    out, seen = [], set()
    for f in flags:
        fid = f["id"]
        if fid in seen:
            ctx.problem("flag id %s is used twice" % fid)
        seen.add(fid)
        if f["type"] not in FLAG_TYPES or f["severity"] not in SEVERITIES:
            ctx.problem("%s: type %s or severity %s is not allowed" % (fid, f["type"], f["severity"]))
        if not f["figures"] or any(n not in BY_NUM for n in f["figures"]):
            ctx.problem("%s: figures %s are not figure numbers" % (fid, f["figures"]))
        where = [where_rec(ctx, fid, at, text) for at, text in f["where"]]
        evidence = [r for r in (resolve(ctx, fid, e) for e in f["evidence"]) if r is not None]
        if not where and f["type"] != "rerender" and fid not in ctx.changed:
            ctx.problem("%s: names no paper line" % fid)
        if not evidence:
            ctx.problem("%s: has no evidence" % fid)
        out.append({"id": fid, "figures": f["figures"], "type": f["type"], "severity": f["severity"],
                    "status": "text-changed" if fid in ctx.changed else "open", "where": where,
                    "issue": f["issue"], "suggest": f["suggest"], "evidence": evidence})
    return out


# ---------------------------------------------------------------------------------------------------- assembly

OPTION_RE = re.compile(r"(?<![\w<-])--[a-z][a-z0-9-]*")
SCRIPT_RE = re.compile(r"figures/scripts/([\w.]+\.(?:py|sh))(?:\s+([a-z]+)\b)?")
BUILD_CMD = "python3 -B figures/scripts/build_manifest.py"
AUDIT_CMD = "python3 -B figures/scripts/audit_figures.py --json figures/figure_audit.json"
DESCRIPTION = ("Figures of tk2026p11 (glove1 12-DOF exoskeleton CAD and flexed-abducted pinch clearance): what each "
               "figure records, the data and sources behind it, how to reproduce it, and open flags for the paper "
               "text. Written by figures/scripts/build_manifest.py; do not edit by hand.")
# Scripts that are neither figure scripts nor helpers a figure script imports.
SCRIPT_ROLES = {
    "p11common.py": "shared paths, pinned commits, house style and sidecar writer",
    "build_manifest.py": "this manifest's builder",
    "audit_figures.py": "audit of every output and of this manifest",
    "extract_revisions.sh": "extracts the pinned glove1 revision trees (git archive)",
    "gate.py": "fail-closed witness and slice gate (writes figures/data/witnesses.json, the per-revision witness "
               "files and gate_log.json)",
    "p11sweep.py": "clearance sweeps (writes figures/data/sweeps)",
    "freeze_council_scores.py": "freezes the council scores behind Fig. 10 (the seat mapping is withheld)",
}
REQUIREMENTS = {
    "figure_scripts": [
        "Python 3.12 with numpy, matplotlib (and contourpy), scipy, trimesh, python-fcl (module fcl), Pillow and "
        "pytest (fig02_pipeline.py collects the glove1 test suite); the versions used are under tools",
        "the design system (tk_plot_style.py) at %s from the paper folder" % DS_REL,
        "Inter-Regular, -Bold, -Italic and -BoldItalic TrueType files in TK_FONT_DIR",
        "the pinned glove1 revision trees in P11_REV_ROOT (figures/scripts/extract_revisions.sh)",
    ],
    "builder": [
        "the figure-script environment (it imports p11common.py and audit_figures.py), without PyMuPDF",
        "P11_REV_ROOT, to resolve every cited glove1 file and line",
    ],
    "audit": ["the figure-script environment plus PyMuPDF (module fitz)"],
}


def check_command(ctx, cmd, what):
    """Every script a command runs exists and spells out its subcommand and each --option the command uses."""
    runs = list(SCRIPT_RE.finditer(cmd))
    paths = [pc.SCRIPTS / m.group(1) for m in runs]
    if not runs or not all(p.is_file() for p in paths):
        ctx.problem("%s: command %r does not run a script under figures/scripts" % (what, cmd))
        return
    texts = {p.name: "\n".join(ctx.lines(p)) for p in paths}

    def spelled(word, names):
        return any(('"%s"' % word) in texts[n] or ("'%s'" % word) in texts[n] for n in names)

    for m, p in zip(runs, paths):
        if m.group(2) and not spelled(m.group(2), [p.name]):
            ctx.problem("%s: figures/scripts/%s has no subcommand %s (command %r)" % (what, p.name, m.group(2), cmd))
    for opt in OPTION_RE.findall(cmd):
        if not spelled(opt, list(texts)):
            ctx.problem("%s: no script of command %r defines %s" % (what, cmd, opt))


def key_numbers(ctx, num):
    """The curated sidecar numbers of figure num, as [{key, value}] (a missing one is a problem)."""
    nums = (ctx.side.get(num) or {}).get("numbers") or {}
    out = []
    for key in KEY_NUMBERS.get(num, []):
        value = dig(nums, key)
        if value is MISSING:
            ctx.problem("figure %d: key number %s is missing from the sidecar" % (num, key))
            continue
        out.append(with_value({"key": "numbers." + key}, value))
    return out


def ds_rec(ctx, name, **extra):
    p = pc.DESIGN / name
    rec = {"path": "%s/%s" % (DS_REL, name)}
    if p.is_file():
        rec["sha256"] = ctx.sha(p)
    else:
        ctx.problem("design system file %s/%s is missing" % (DS_REL, name))
    rec.update(extra)
    return rec


def scripts_inventory(ctx, figs):
    """Every file under figures/scripts with its SHA-256 and role; an unexplained file is a problem."""
    imported = {}
    for num, rec in sorted(figs.items()):
        for name in rec["local_imports"]:
            imported.setdefault(name, []).append(num)
    fig_of = {f[2]: f[0] for f in FIGS}
    out = []
    for p in sorted(q for q in pc.SCRIPTS.iterdir() if q.is_file()):
        rec = {"path": pc.rel(p), "sha256": ctx.sha(p)}
        if p.name in fig_of:
            rec["role"] = "script of figure %d" % fig_of[p.name]
        elif p.name in SCRIPT_ROLES:
            rec["role"] = SCRIPT_ROLES[p.name]
        elif p.name in imported:
            rec["role"] = "helper"
        else:
            ctx.problem("figures/scripts/%s is not a figure script, a helper a figure imports or a known tool"
                        % p.name)
            continue
        if p.name in imported:
            rec["imported_by_figures"] = imported[p.name]
        out.append(rec)
    return out


def reproduce_steps(ctx):
    figure_cmds = [ctx.side[f[0]]["command"] for f in FIGS if f[0] in ctx.side]
    steps = [
        ("Extract the pinned glove1 revision trees (r10, r11, r12) into P11_REV_ROOT", [EXTRACT_CMD]),
        ("Witness gate, before any sweep: recompute every recorded witness at every revision (writes "
         "figures/data/witnesses.json, the per-revision witness files and the witness section of gate_log.json)",
         [GATE_CMD["witness"]]),
        ("Clearance sweeps into figures/data/sweeps (data_files gives each grid's own command)", [SWEEP_ALL]),
        ("Slice gate: every refined R12 panel minimum at or above the full-domain R12 minima", [GATE_CMD["slices"]]),
        ("Freeze the council scores behind Fig. 10 from the audit snapshot (the seat mapping is withheld; only its "
         "SHA-256 is stored)", [FREEZE_CMD]),
        ("Figures, in any order (fig08_delta_and_slices.py imports fig05_heatmaps.py)", figure_cmds),
        ("This manifest", [BUILD_CMD]),
        ("Audit every output and this manifest", [AUDIT_CMD]),
        ("Check that the manifest is still current", [BUILD_CMD + " --check"]),
    ]
    out = []
    for k, (what, cmds) in enumerate(steps, 1):
        for cmd in cmds:
            check_command(ctx, cmd, "reproduce step %d" % k)
        out.append({"step": k, "what": what, "commands": cmds})
    return out


def assemble(ctx, envs, figs, data_files, flags, counts):
    """The manifest, in reading order."""
    by_fig = {f[0]: [] for f in FIGS}
    for flag in flags:
        for n in flag["figures"]:
            by_fig[n].append(flag["id"])
    figures = []
    for num, stem, _, subject, _ in FIGS:
        env, rec = envs.get(num), figs.get(num)
        if env is None or rec is None:
            continue  # already a problem
        want_env = "figure*" if rec["width_class"] == "wide" else "figure"
        if env["environment"] != want_env:
            ctx.problem("figure %d: a %s in figure sits in a %s environment at %s:%d (expected %s)"
                        % (num, rec["size_in"][0], env["environment"], env["file"], env["begin_line"], want_env))
        inc = env["include"]
        sources = dict(rec["sources"])
        sources.update(counts.get(num) or {})
        figures.append({
            "number": num,
            "stem": stem,
            "label": "fig:" + stem,
            "subject": subject,
            "kind": rec["kind"],
            "tex": {"file": env["file"], "environment": env["environment"], "placement": env["placement"],
                    "begin_line": env["begin_line"], "include_line": env["include_line"],
                    "caption_line": env["caption_line"], "label_line": env["label_line"], "end_line": env["end_line"],
                    "command": inc["command"], "width_option": inc["width"], "include_text": inc["text"],
                    "include_flag": include_flag(inc, rec["width_class"] or "wide"),
                    "referenced_at": env["referenced_at"]},
            "size_in": rec["size_in"],
            "width_class": rec["width_class"],
            "png_dpi": rec["png_dpi"],
            "outputs": rec["outputs"],
            "script": rec["script"],
            "local_imports": rec["local_imports"],
            "data": rec["data"],
            "gates": rec["gates"],
            "sources": sources,
            "key_numbers": key_numbers(ctx, num),
            "honesty": rec["honesty"],
            "sidecar_notes": rec["sidecar_notes"],
            "open_flags": by_fig[num],
        })
    for rec in data_files:
        if "producer" in rec:
            check_command(ctx, rec["producer"]["command"], rec["path"])
    sections = [{"path": "sections/" + name, "sha256": ctx.sha(pc.PAPERDIR / "sections" / name)}
                for _, name in sorted(ctx.secfile.items())]
    revisions = {rev: {"commit": pc.COMMITS[rev], "short": pc.SHORT[rev]} for rev in pc.COMMITS}
    revisions["r12"]["provisional"] = True
    sev, typ = Counter(f["severity"] for f in flags), Counter(f["type"] for f in flags)
    summary = {
        "figures": len(figures),
        "data_files": len(data_files),
        "paper_sections": len(sections),
        "open_flags": len(flags),
        "by_severity": {s: sev[s] for s in SEVERITIES if sev[s]},
        "by_type": {t: typ[t] for t in FLAG_TYPES if typ[t]},
        "must": [f["id"] for f in flags if f["severity"] == "must"],
        "text_changed": sorted(ctx.changed),
    }
    return {
        "schema": MANIFEST_SCHEMA,
        "paper": pc.PAPER,
        "description": DESCRIPTION,
        "summary": summary,
        "builder": {"path": pc.rel(BUILDER), "sha256": ctx.sha(BUILDER), "command": BUILD_CMD},
        "audit": {"path": pc.rel(AUDIT), "sha256": ctx.sha(AUDIT), "record": "figures/figure_audit.json",
                  "command": AUDIT_CMD},
        "common": {"path": "figures/scripts/p11common.py", "sha256": ctx.sha(pc.SCRIPTS / "p11common.py")},
        "design_system": {"path": DS_REL,
                          "tk_plot_style": ds_rec(ctx, "tk_plot_style.py", version=pc.tk.__version__),
                          "tk_series_sty": ds_rec(ctx, "tk_series.sty"),
                          "visual_rubric": ds_rec(ctx, "visual_rubric.md")},
        "revisions": revisions,
        "latest_verified": dict(pc.LATEST_VERIFIED),
        "honesty": pc.HONESTY,
        "env": dict(pc.ENV_NOTE),
        "tools": ctx.tools,
        "requirements": REQUIREMENTS,
        "reproduce": reproduce_steps(ctx),
        "house_style": HOUSE_STYLE,
        "notes": NOTES,
        "paper_sections": sections,
        "scripts": scripts_inventory(ctx, figs),
        "figures": figures,
        "data_files": data_files,
        "derived": ctx.derived,
        "open_flags": flags,
    }


# -------------------------------------------------------------------------------------------------------- main

def manifest_text(manifest):
    """The exact text pc.dump_json writes."""
    return json.dumps(manifest, indent=2, ensure_ascii=False, default=pc._jsonable) + "\n"


def leak_problems(ctx, text, what):
    """Absolute paths, banned hexes and reviewer codenames, reported by line number only."""
    home = "~" + "/"
    for name, found in (("an absolute path", pc.G3.search(text)), ("a banned hex", BANNED_HEX_RE.search(text)),
                        ("a reviewer codename", CODENAME_RE.search(text))):
        if found:
            ctx.problem("%s: %s at line %d" % (what, name, text.count("\n", 0, found.start()) + 1))
    if home in text:
        ctx.problem("%s: a home-relative path at line %d" % (what, text.count("\n", 0, text.index(home)) + 1))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build figures/figure_manifest.json for tk2026p11.")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; compare the manifest this run would write with the one on disk")
    ap.add_argument("--no-mtime", action="store_true", help="skip the outputs-newer-than-inputs check")
    ap.add_argument("--allow-changed-text", action="store_true",
                    help="record a flag whose quoted text left its line as text-changed instead of failing")
    args = ap.parse_args(argv)
    ctx = Ctx(args)
    envs = scan_tex(ctx)
    figs = check_figures(ctx)
    counts = {2: check_claims(ctx), 4: check_bars(ctx)}
    data_files = collect_data(ctx)
    derive(ctx)
    flags = finalize_flags(ctx, build_flags(ctx, envs, figs))
    manifest = assemble(ctx, envs, figs, data_files, flags, counts)
    text = manifest_text(manifest)
    leak_problems(ctx, text, "figure_manifest.json")
    leak_problems(ctx, BUILDER.read_text(encoding="utf-8"), "build_manifest.py")
    if ctx.problems:
        for msg in ctx.problems:
            print("[problem] " + msg)
        print("[manifest] %d problem(s); nothing written" % len(ctx.problems))
        return 1
    s = manifest["summary"]
    counted = "%d figures, %d data files, %d paper sections, %d open flags" % (
        s["figures"], s["data_files"], s["paper_sections"], s["open_flags"])
    if args.check:
        old = MANIFEST.read_text(encoding="utf-8") if MANIFEST.is_file() else ""
        if old == text:
            print("[manifest] current: %s (%s)" % (pc.rel(MANIFEST), counted))
            return 0
        a, b = old.splitlines(), text.splitlines()
        k = next((i for i in range(max(len(a), len(b))) if i >= len(a) or i >= len(b) or a[i] != b[i]), 0)
        print("[manifest] %s differs from a rebuild; first difference at line %d" % (pc.rel(MANIFEST), k + 1))
        print("  on disk: %s" % (a[k].strip() if k < len(a) else "(end of file)"))
        print("  rebuilt: %s" % (b[k].strip() if k < len(b) else "(end of file)"))
        return 1
    pc.dump_json(MANIFEST, manifest)
    if MANIFEST.read_text(encoding="utf-8") != text:
        print("[problem] the written manifest differs from the text that was checked")
        return 1
    print("[manifest] wrote %s: %s" % (pc.rel(MANIFEST), counted))
    print("  by severity: " + ", ".join("%s %d" % kv for kv in s["by_severity"].items()))
    print("  by type: " + ", ".join("%s %d" % kv for kv in s["by_type"].items()))
    if s["text_changed"]:
        print("  text changed: " + ", ".join(s["text_changed"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

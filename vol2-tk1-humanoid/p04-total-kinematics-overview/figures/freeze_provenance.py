#!/usr/bin/env python3
"""Freeze every number printed in the Paper 04 figures, with its provenance.

Run once, by hand, when the evidence changes:

    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/freeze_provenance.py

``make_all.py`` never calls this script unless it is given ``--refreeze``; the
figure scripts read only the frozen ``data/<figure>.json`` files.

Where a number comes from, in order of preference:

1. ``computed``  recomputed here from a pinned git object (a file count, a
   blob size, an XML or JSON parse) or from the frozen council ledger;
2. ``derived``   arithmetic on other frozen entries (ratios), re-checked here;
3. ``git``       a line in a tracked file of the owning repository at one of
   the pinned commits of Paper 04, Appendix A (``git grep -F``);
4. ``report``    a line in a council or audit report of the 2026-12-07 audit
   (report names keep their track but the reviewing seat is written
   ``{seat}``; seat model names in excerpts are written ``[seat]``);
5. ``paper``     only the Paper 04 prose states it. These are listed in
   ``data/provenance_summary.json`` under ``paper_only``.

Inputs are read-only. Every excerpt is scrubbed of absolute paths. Locations
are relative to ``TK_PROJECTS_DIR`` (default: four folders above this file) and
``TK_AUDIT_DIR`` (default: ``<projects>/../scratch/2026-12-07-tk-full-audit``).

Options: ``--probe`` prints where each entry was found and writes nothing.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
DATA = HERE / "data"
SECTIONS = PAPER / "sections"
PROJECTS = Path(os.environ.get("TK_PROJECTS_DIR", HERE.parents[3]))
AUDIT = Path(os.environ.get("TK_AUDIT_DIR",
                            PROJECTS.parent / "scratch" / "2026-12-07-tk-full-audit"))
LEDGER = AUDIT / "council_scores.tsv"
REPORTS = AUDIT / "reports"
LEDGER_LINES = 609          # physical lines frozen (header + 605 rows + 3 irregular)
SCHEMA = "tk-p04-figure-data/1"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from p04_tokens import decimals, tokens, values  # noqa: E402

# Pinned commits, Paper 04 Appendix A (sections/08_appendices.tex). The first
# pin of each repository is searched first.
REPOS = {
    "tk1": ("robot", ["744e8cc0", "eaddb6e1", "14990fa5", "a48b3d02", "7197f8e3", "167fc7e"]),
    "hand1": ("tkhand", ["764b939", "1b875b0", "336cc74", "dc9dab3", "0ddae41"]),
    "glove1": ("glove1", ["3239eae", "be72db4", "5f38a93", "eeb437d"]),
    "dog1": ("dog1", ["27fecef", "2857db4", "3471847", "55c53c0"]),
    "robotics-builds": ("robotics-builds", ["177f532"]),
    "site": ("totalkinematics.tech", ["65bfe3f"]),
}
REPORT_TOKENS = {
    "tk1": {"tk1", "kinebench"}, "hand1": {"hand1"}, "glove1": {"glove1"},
    "dog1": {"dog1"}, "robotics-builds": {"robotics", "rb", "so101", "xlerobot"},
    "site": {"site", "preexport"},
}
SEATS = ("neon", "carbon", "opus")
SEAT_RE = re.compile(r"(?i)claude|opus|gemini|neon|carbon|gpt-?\d*|codex|sonnet|haiku")
# home-directory tokens built by concatenation (as _design_system/validate_bib.py does)
# so a plain grep of this file for leaked paths stays empty; the pattern is unchanged
_HOME_TOKENS = ("/" + "Users/", "/" + "home/", "~" + "/")
ABS_RE = re.compile("(" + "|".join(_HOME_TOKENS) + r")[^\s'\"`)\]]*")
SKIP_PATHS = (":!*.step", ":!*.stp", ":!*.stl", ":!*.3mf", ":!*.svg", ":!*.obj",
              ":!*.dxf", ":!*.gltf", ":!*.glb", ":!*package-lock.json", ":!*.lock",
              ":!*.min.js", ":!*.map", ":!*.bin", ":!*.gz", ":!*.png", ":!*.jpg")
CODE_EXT = {".py", ".c", ".cc", ".cpp", ".h", ".hpp", ".ino", ".ts", ".tsx", ".js",
            ".mjs", ".swift", ".rs", ".json", ".yaml", ".yml", ".xml", ".toml",
            ".csv", ".txt", ".ini", ".cfg"}


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def scrub(s: str, n: int = 160, needle: str | None = None) -> str:
    """Excerpt of ``s`` (a window around ``needle``) without paths or seat names."""
    s = " ".join(s.split())
    if needle and len(s) > n:
        k = s.find(needle)
        if k >= 0:
            a = max(0, min(k - (n - len(needle)) // 2, len(s) - n))
            s = ("\u2026" if a > 0 else "") + s[a:a + n] + ("\u2026" if a + n < len(s) else "")
    s = ABS_RE.sub("[path]", s)
    s = SEAT_RE.sub("[seat]", s)
    return s if len(s) <= n + 2 else s[: n - 1] + "\u2026"


def git(repo_dir: str, *args, check=True) -> bytes:
    return subprocess.run(["git", "-C", str(PROJECTS / repo_dir), *args],
                          capture_output=True, check=check).stdout


# ---------------------------------------------------------------------------
# pins
# ---------------------------------------------------------------------------
FULL: dict[tuple[str, str], str] = {}


def full(repo: str, pin: str) -> str:
    key = (repo, pin)
    if key not in FULL:
        FULL[key] = git(REPOS[repo][0], "rev-parse", f"{pin}^{{commit}}").decode().strip()
    return FULL[key]


def show(repo: str, pin: str, path: str) -> bytes:
    return git(REPOS[repo][0], "show", f"{full(repo, pin)}:{path}")


def ls_tree(repo: str, pin: str) -> list[tuple[str, int]]:
    out = git(REPOS[repo][0], "ls-tree", "-r", "-l", "-z", full(repo, pin))
    rows = []
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        parts = meta.split()
        size = int(parts[3]) if parts[3] != b"-" else -1
        rows.append((path.decode(), size))
    return rows


def gitref(repo: str, pin: str, path: str | None = None, **kw) -> dict:
    d = {"repo": REPOS[repo][0], "commit": full(repo, pin)}
    if path:
        d["path"] = path
    d.update(kw)
    return d


# ---------------------------------------------------------------------------
# ledger
# ---------------------------------------------------------------------------
def ledger_rows() -> tuple[list[dict], dict]:
    raw = LEDGER.read_bytes().split(b"\n")[:LEDGER_LINES]
    frozen = b"\n".join(raw) + b"\n"
    recs: list[tuple[int, list[str]]] = []
    for i, line in enumerate(raw[1:], start=2):
        cols = line.decode("utf-8").split("\t")
        if len(cols) < 12 and recs:          # continuation of the previous note
            recs[-1][1][-1] += " " + line.decode("utf-8")
            continue
        recs.append((i, cols))
    rows = []
    for i, c in recs:
        if len(c) == 14:                      # line 278: timestamp + quoted fields
            _ts, repo, slc, rnd, sha, _seat, _model, score, verdict, crit, maj, mnr = c[:12]
            rnd = rnd.strip('"').lstrip("R")
            score = score.strip('"').split("/")[0]
        else:
            rnd, repo, slc, sha, _seat, score, verdict, crit, maj, mnr = c[:10]
        rows.append({"row": i, "round": int(str(rnd).lstrip("R")), "repo": repo, "slice": slc,
                     "sha": sha[:8] if len(sha) > 12 else sha, "score": int(score),
                     "verdict": verdict, "critical": int(crit), "major": int(maj),
                     "minor": int(mnr), "line_sha256": sha256(raw[i - 1])})
    info = {"file": "council_scores.tsv", "frozen_physical_lines": f"1-{LEDGER_LINES}",
            "frozen_sha256": sha256(frozen), "records": len(rows)}
    return rows, info


# ---------------------------------------------------------------------------
# computed sources
# ---------------------------------------------------------------------------
def c_tk1_hinges():
    path = "assets/tk1.xml"
    xml = show("tk1", "744e8cc0", path)
    root = ET.fromstring(xml)
    wb = root.find("worldbody")
    joints = list(wb.iter("joint"))
    assert all(j.get("type", "hinge") == "hinge" for j in joints)
    assert len(list(wb.iter("freejoint"))) == 1
    return len(joints), gitref("tk1", "744e8cc0", path, blob_sha256=sha256(xml),
                               method="hinge <joint> elements under <worldbody>; "
                                      "the floating base is one <freejoint>")


def c_tk1_mass():
    path = "assets/tk1.xml"
    xml = show("tk1", "744e8cc0", path)
    wb = ET.fromstring(xml).find("worldbody")
    ms = [float(i.get("mass")) for i in wb.iter("inertial") if i.get("mass")]
    return sum(ms), gitref("tk1", "744e8cc0", path, blob_sha256=sha256(xml),
                           method=f"sum of the {len(ms)} <inertial mass> values "
                                  f"(bottom-up CAD inertials) = {sum(ms):.4f} kg")


def c_tk1_inertials_bytes():
    path = "assets/inertials.json"
    b = show("tk1", "744e8cc0", path)
    return len(b), gitref("tk1", "744e8cc0", path, blob_sha256=sha256(b),
                          method="blob size in bytes")


def c_tk1_links():
    path = "assets/inertials.json"
    b = show("tk1", "744e8cc0", path)
    d = json.loads(b)
    n = sum(1 for v in d.values() if isinstance(v, dict) and "inertia" in v)
    return n, gitref("tk1", "744e8cc0", path, blob_sha256=sha256(b),
                     method="links with a mass, center of mass and inertia tensor")


def _count(repo, pin, pred, what):
    rows = ls_tree(repo, pin)
    n = sum(1 for p, _ in rows if pred(p))
    return n, gitref(repo, pin, method=what)


def c_hand1_stls():
    return _count("hand1", "764b939", lambda p: p.startswith("stl/") and p.lower().endswith(".stl"),
                  "tracked *.stl files under stl/")


def c_hand1_svgs():
    return _count("hand1", "764b939",
                  lambda p: p.startswith("docs/guide/img/") and p.lower().endswith(".svg"),
                  "tracked *.svg files under docs/guide/img/")


def c_dog1_stls():
    a = _count("dog1", "27fecef", lambda p: p.startswith("stl/") and p.lower().endswith(".stl"),
               "tracked *.stl files under stl/")
    b = _count("dog1", "3471847", lambda p: p.startswith("stl/") and p.lower().endswith(".stl"),
               "tracked *.stl files under stl/")
    assert a[0] == b[0]
    info = dict(a[1])
    info["also_at"] = full("dog1", "3471847")
    return a[0], info


def c_rb_builds():
    rows = ls_tree("robotics-builds", "177f532")
    dirs = sorted({p.split("/")[1] for p, _ in rows if p.startswith("builds/") and p.count("/") >= 2})
    return len(dirs), gitref("robotics-builds", "177f532", method="folders under builds/: "
                             + ", ".join(dirs))


CAD_EXT = (".step", ".stp", ".stl", ".3mf", ".f3d", ".sldprt", ".glb", ".gltf", ".obj")


def c_rb_cad_bins():
    return _count("robotics-builds", "177f532", lambda p: p.lower().endswith(CAD_EXT),
                  "tracked CAD binaries (" + ", ".join(e[1:] for e in CAD_EXT) + ")")


def _site_bins():
    return [(p, s) for p, s in ls_tree("site", "65bfe3f")
            if p.startswith("public/") and p.endswith(".bin.gz")]


def c_site_bins():
    b = _site_bins()
    return len(b), gitref("site", "65bfe3f", method="tracked public/**/*.bin.gz archives, "
                          f"{sum(s for _, s in b)} B in total")


def c_site_robots():
    robots = sorted({p.split("/")[1] for p, _ in _site_bins()} - {"scene"})
    return len(robots), gitref("site", "65bfe3f", method="robot folders holding .bin.gz "
                               "archives under public/ (scene excluded): " + ", ".join(robots))


def c_kb_tasks():
    path = "kinebench/tasks.py"
    src = show("tk1", "a48b3d02", path).decode()
    start = src.index("TASKS: dict[str, Task] = {")
    body = src[start:]
    depth, end = 0, None
    for k, ch in enumerate(body):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = k
                break
    n = len(re.findall(r"\bTask\(", body[:end]))
    return n, gitref("tk1", "a48b3d02", path, blob_sha256=sha256(src.encode()),
                     method="Task(...) constructors in the TASKS registry")


def c_site_task_snapshot():
    path = "src/data/kinebench.json"
    b = show("site", "65bfe3f", path)
    d = json.loads(b)
    site = len(d["oracle"])
    kb, kbinfo = c_kb_tasks()
    return site, {"site": gitref("site", "65bfe3f", path, blob_sha256=sha256(b),
                                 method="entries in the oracle list of the pinned snapshot"),
                  "kinebench": kbinfo, "values": [site, kb]}


def c_ledger_seats(repo):
    def fn():
        rows, info = ledger_rows()
        n = sum(1 for r in rows if r["repo"] == repo)
        return n, dict(info, method=f"council seat rows with repo = {repo}",
                       frozen_table="data/council_seats_606.tsv")
    return fn


def c_ledger_total():
    rows, info = ledger_rows()
    return len(rows), dict(info, method="all council seat rows",
                           frozen_table="data/council_seats_606.tsv")


def c_ledger_scores(repo, rnd, sha):
    def fn():
        rows, info = ledger_rows()
        sel = [r for r in rows if r["repo"] == repo and r["round"] == rnd and r["sha"].startswith(sha)]
        return sorted(r["score"] for r in sel), dict(
            info, method=f"scores of the council seats with repo = {repo}, round = {rnd}, "
                         f"sha = {sha}", rows=[r["row"] for r in sel],
            line_sha256=[r["line_sha256"] for r in sel])
    return fn


def _hand1_joint_rows():
    path = "firmware/config.h"
    src = show("hand1", "764b939", path)
    text = src.decode()
    start = text.index("JOINTS[NUM_JOINTS] = {")
    body = text[start:text.index("};", start)]
    rows = []
    for m in re.finditer(r'\{\s*"(J\d+)",\s*"(\w+)",([^}]*)\}', body):
        f = [x.strip() for x in m.group(3).split(",")]
        assert len(f) == 11, m.group(0)
        rows.append((m.group(1), m.group(2), int(f[8])))      # field 11: coupled
    return rows, src, path


def c_hand1_dof():
    rows, src, path = _hand1_joint_rows()
    return len(rows), gitref("hand1", "764b939", path, blob_sha256=sha256(src),
                             method="rows of the JOINTS[NUM_JOINTS] table written by "
                                    "firmware/gen_config.py (one servo per row)")


def c_hand1_passive():
    rows, src, path = _hand1_joint_rows()
    drv = [f"{c} {n}" for c, n, k in rows if k]
    return len(drv), gitref("hand1", "764b939", path, blob_sha256=sha256(src),
                            method="JOINTS rows with coupled != 0, each driving one passive "
                                   "joint (1: PIP drives DIP, 2: thumb MCP drives IP): "
                                   + ", ".join(drv))


def _hand1_hull_parts():
    import ast
    import base64
    import struct
    import zlib
    path = "cad/_collision_hulls.py"
    src = show("hand1", "764b939", path)
    blob = None
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "_BLOB_B64"
                                                for t in node.targets):
            blob = ast.literal_eval(node.value)
    raw = zlib.decompress(base64.b64decode(blob))
    (n_links,), pos, nvs = struct.unpack_from("<H", raw, 0), 2, []
    for _ in range(n_links):
        name_len, n_parts = struct.unpack_from("<BH", raw, pos)
        pos += 3 + name_len
        for _ in range(n_parts):
            (nv,) = struct.unpack_from("<H", raw, pos)
            pos += 2 + 12 * nv                                  # nv float32 xyz vertices
            nvs.append(nv)
    assert pos == len(raw)
    return n_links, nvs, src, path


def c_hand1_hulls():
    n_links, nvs, src, path = _hand1_hull_parts()
    return len(nvs), gitref("hand1", "764b939", path, blob_sha256=sha256(src),
                            method=f"convex parts in the zlib-compressed _BLOB_B64 hull table "
                                   f"({n_links} links, {len(nvs)} parts)")


def c_hand1_hull_verts():
    n_links, nvs, src, path = _hand1_hull_parts()
    assert min(nvs) == max(nvs)
    return max(nvs), gitref("hand1", "764b939", path, blob_sha256=sha256(src),
                            method=f"vertices per hull part; all {len(nvs)} parts have {max(nvs)}")


def _tk1_csv(path, pin="744e8cc0"):
    import csv
    import io
    b = show("tk1", pin, path)
    return list(csv.DictReader(io.StringIO(b.decode("utf-8")))), b


def c_tk1_unique():
    rows, b = _tk1_csv("cad/out/parts.csv")
    return len(rows), gitref("tk1", "744e8cc0", "cad/out/parts.csv", blob_sha256=sha256(b),
                             method="rows of the generated part list (one per unique part)")


def c_tk1_parts():
    rows, b = _tk1_csv("cad/out/parts.csv")
    return sum(int(r["qty"]) for r in rows), gitref(
        "tk1", "744e8cc0", "cad/out/parts.csv", blob_sha256=sha256(b),
        method="sum of the qty column of the generated part list")


def c_tk1_fasteners():
    def total(pin):
        rows, b = _tk1_csv("cad/out/fasteners.csv", pin)
        return sum(int(float(r["qty_on_robot"] or 0)) for r in rows), b
    n, b = total("744e8cc0")
    later = {}
    for pin in REPOS["tk1"][1][1:]:
        try:
            later[pin] = total(pin)[0]
        except (subprocess.CalledProcessError, KeyError, UnicodeDecodeError):
            pass
    return n, gitref("tk1", "744e8cc0", "cad/out/fasteners.csv", blob_sha256=sha256(b),
                     method="sum of qty_on_robot in the generated fastener list",
                     same_file_at_other_pins={full("tk1", p): v for p, v in later.items()})


XREPO_LIVE = r"hand1_parameters\(\)|(?<![\"'])\bHAND1_REPO\b(?![\"'])|find_hand1_repo\(os\.environ"


def c_glove1_xrepo_tests():
    pin = "be72db4"
    defs = []
    for f, _ in ls_tree("glove1", pin):
        if not (f.startswith("tests/") and f.endswith(".py")):
            continue
        for blk in re.split(r"(?m)^(?=(?:@[^\n]*\n)*def |class )", show("glove1", pin, f).decode()):
            m = re.search(r"(?m)^def (\w+)", blk)
            if m:
                defs.append((f, m.group(1), blk))
    helpers: set[str] = set()

    def pat():
        return re.compile(XREPO_LIVE + "".join(r"|\b%s\(" % h for h in sorted(helpers)))
    grew = True
    while grew:
        grew, p = False, pat()
        for f, name, blk in defs:
            body = blk.split("\n", 1)[1] if "\n" in blk else ""
            if (not name.startswith("test_") and name not in helpers
                    and name != "find_hand1_repo" and p.search(body)):
                helpers.add(name)
                grew = True
    p = pat()
    hits = sorted(f"{f}::{n}" for f, n, blk in defs if n.startswith("test_") and p.search(blk))
    return len(hits), gitref("glove1", pin, method="test functions under tests/ that load the "
                             "hand1 checkout (hand1_parameters(), HAND1_REPO, or a helper that "
                             "does); the R33 runs with HAND1_REPO set report 0 skipped",
                             tests=hits, helpers=sorted(helpers))


COMPUTED = {
    "tk1_hinges": c_tk1_hinges, "tk1_mass": c_tk1_mass,
    "hand1_dof": c_hand1_dof, "hand1_passive": c_hand1_passive, "hand1_hulls": c_hand1_hulls,
    "hand1_hull_verts": c_hand1_hull_verts, "tk1_unique": c_tk1_unique, "tk1_parts": c_tk1_parts,
    "tk1_fasteners": c_tk1_fasteners, "glove1_xrepo_tests": c_glove1_xrepo_tests,
    "tk1_inertials_bytes": c_tk1_inertials_bytes, "tk1_links": c_tk1_links,
    "hand1_stls": c_hand1_stls, "hand1_svgs": c_hand1_svgs, "dog1_stls": c_dog1_stls,
    "rb_builds": c_rb_builds, "rb_cad_bins": c_rb_cad_bins, "site_bins": c_site_bins,
    "site_robots": c_site_robots, "kb_tasks": c_kb_tasks,
    "site_task_snapshot": c_site_task_snapshot,
    "seats_tk1": c_ledger_seats("tk1"), "seats_hand1": c_ledger_seats("hand1"),
    "seats_glove1": c_ledger_seats("glove1"), "seats_dog1": c_ledger_seats("dog1"),
    "seats_rb": c_ledger_seats("robotics-builds"), "seats_site": c_ledger_seats("site"),
    "seats_total": c_ledger_total,
    "scores_glove1_r33": c_ledger_scores("glove1", 33, "be72db4"),
    "scores_dog1_r31": c_ledger_scores("dog1", 31, "3471847"),
}

# ---------------------------------------------------------------------------
# registry
# ---------------------------------------------------------------------------
POOL: dict[str, dict] = {}


def E(id, text, repo, *needles, unit="", ctx="", printed=True, computed=None, derived=None,
      path=None, rpt=None, need_all=False, pn=None, skip=()):
    assert id not in POOL, id
    POOL[id] = dict(id=id, text=text, repo=repo, needles=list(needles), unit=unit, ctx=ctx,
                    printed=printed, computed=computed, derived=derived, path=path, rpt=rpt,
                    need_all=need_all, pn=pn, skip=set(skip))


# --- platform identity (hero, artifact graph) --------------------------------
E("tk1_dof", "26-DOF", "tk1", unit="DOF", ctx="tk1 actuated hinge joints (LEGS configuration)",
  computed="tk1_hinges")
E("tk1_mass", "21.773 kg", "tk1", unit="kg", ctx="tk1 bottom-up CAD mass", computed="tk1_mass")
E("hand1_dof", "18-DOF", "hand1", unit="DOF", ctx="hand1 actuated joints (one servo each)",
  computed="hand1_dof")
E("hand1_passive", "5 passive", "hand1", unit="joints",
  ctx="hand1 passive joints driven by a coupled actuated joint", computed="hand1_passive")
E("glove1_dof", "13-DOF", "glove1", "NUM_JOINTS 13", unit="DOF", ctx="glove1 measured joints")
E("dog1_dof", "12-DOF", "dog1", "12-DOF", "12 DOF", "twelve", unit="DOF",
  ctx="dog1 actuated joints")
E("dog1_capstan", "9.6:1", "dog1", "9.6:1", "9.6 : 1", unit="ratio",
  ctx="dog1 rope-capstan reduction")
E("dog1_cad_mass", "8.940 kg", "dog1", "8.940", "8.94 kg", unit="kg",
  ctx="dog1 bottom-up CAD mass")
E("teleop_angles", "13 angles", ("glove1", "hand1"), "NUM_JOINTS 13", unit="angles",
  ctx="glove1 joint angles streamed to hand1")
E("teleop_dofs", "15 DOFs", ("glove1", "hand1"), "len(driven) == 15", unit="DOF",
  ctx="hand1 joints commanded by teleoperation (glove1 tests/test_mapping.py)")
E("teleop_dofs_adj", "15-DOF", ("glove1", "hand1"), "len(driven) == 15", unit="DOF",
  ctx="hand1 joints commanded by teleoperation (glove1 tests/test_mapping.py)")
E("teleop_tests", "5/5", ("glove1", "hand1"), unit="tests",
  ctx="live cross-repository teleoperation tests at glove1 R33", computed="glove1_xrepo_tests")
E("teleop_zero", "J16\u2013J18 at 0\u00b0", ("hand1", "glove1"), "J16", "J18", unit="deg",
  ctx="hand1 joints the glove does not measure are held at zero")
E("kb_tasks", "7 tasks", "tk1", unit="tasks", ctx="KineBench task registry", computed="kb_tasks")
E("mcp_tools", "14 MCP tools", "tk1", "14 MCP tools", "14 tools", "fourteen tools",
  unit="tools", ctx="tk1 MCP server tools")
E("rb_builds", "6 builds", "robotics-builds", unit="builds", ctx="robotics-builds platform specs",
  computed="rb_builds")
E("rb_specs", "6 platform specs", "robotics-builds", unit="builds",
  ctx="robotics-builds platform specs", computed="rb_builds")
E("rb_pytest", "989/989", "robotics-builds", "989/989", "989 passed", unit="tests",
  ctx="robotics-builds pytest")
E("site_16bit", "16-bit", "site", "16-bit", "Uint16", "uint16", unit="bit",
  ctx="quantized vertex positions in the site meshes")

# --- artifact graph ------------------------------------------------------------
E("tk1_unique", "56 unique", "tk1", unit="parts", ctx="tk1 unique CAD parts",
  computed="tk1_unique")
E("tk1_parts", "88 parts", "tk1", unit="parts", ctx="tk1 CAD part instances", computed="tk1_parts")
E("tk1_inertials_bytes", "18725 B", "tk1", unit="B", ctx="assets/inertials.json at cad-spec-r12",
  computed="tk1_inertials_bytes")
E("tk1_links", "32/32", "tk1", unit="links",
  ctx="tk1 bodies in assets/inertials.json (27 humanoid links plus the module:top, "
      "module:stand, module:wheels and two wheel bodies), each carrying CAD mass, center of mass "
      "and inertia tensor",
  computed="tk1_links")
E("tk1_poses", "138 poses", "tk1", "138 poses", "138-pose", "138 pose", unit="poses",
  ctx="tk1 offline B-Rep clash sweep")
E("tk1_poses_adj", "138-pose", "tk1", "138-pose", "138 poses", "138 pose", unit="poses",
  ctx="tk1 offline B-Rep clash sweep")
E("hand1_stls", "55 STLs", "hand1", unit="files", ctx="hand1 tracked STL files",
  computed="hand1_stls")
E("hand1_hulls", "77 hulls", "hand1", unit="hulls", ctx="hand1 convex collision hulls",
  computed="hand1_hulls")
E("hand1_guide_pages", "73-page", "hand1", "73-page", "73 pages", "73 page", unit="pages",
  ctx="hand1 build guide")
E("hand1_svgs", "194 SVGs", "hand1", unit="files", ctx="hand1 guide illustrations",
  computed="hand1_svgs")
E("hand1_stl_repro", "55/55", "hand1", "byte-identical rebuild of all 55 watertight STLs",
  unit="files", ctx="hand1 STLs byte-identical on a fresh rebuild at the R14 pin (764b939)",
  rpt="r14-hand1")
E("hand1_coverage", "0.002 mm", "hand1", "0.002 mm", "0.002mm", "COVERAGE", unit="mm",
  ctx="hand1 hull coverage resolution")
E("hand1_overflows", "0/73", "hand1", "0 overflows** across all 73 pages", unit="pages",
  ctx="hand1 guide layout overflows (headless Chrome measure())", rpt="hand1-cad")
E("glove1_stream", "13-joint", "glove1", "NUM_JOINTS 13", unit="joints",
  ctx="glove1 joint-angle stream")
E("dog1_stls", "28 STLs", "dog1", unit="files", ctx="dog1 tracked STL files",
  computed="dog1_stls")
E("dog1_sim_mass", "7.53 kg", "dog1", "7.53 kg", unit="kg", ctx="dog1 MuJoCo model mass")
E("dog1_stl_repro", "28/28", "dog1", "28/28", unit="files", ctx="dog1 STLs byte-identical")
E("dog1_gates", "27/27", "dog1", "All 27 gate keys pass", unit="keys",
  ctx="dog1 FEA gate keys passing (each 5/5 gates on each side)", rpt="dog1-cad-docs")
E("rb_cad_bins", "0 CAD binaries", "robotics-builds", unit="files",
  ctx="CAD binaries tracked in robotics-builds", computed="rb_cad_bins")
E("tk1_hip_pre", "13.28 N\u00b7m", ("robotics-builds", "tk1"), "13.28", unit="N\u00b7m",
  ctx="tk1 right hip roll demand before the clamp")
E("site_bins", "9 .bin.gz", "site", unit="files", ctx="site mesh and motion archives",
  computed="site_bins")
E("site_robots", "4 robots", "site", unit="robots", ctx="robots with archives on the site",
  computed="site_robots")
E("site_playwright", "23/23", "site", "23/23 checks passed", "from 'playwright'", unit="checks",
  ctx="site browser checks (scripts/checks.mjs drives Playwright Chromium)", need_all=True)
E("site_task_snapshot", "6- vs 7-task", ("site", "tk1"), unit="tasks",
  ctx="site public/ KineBench snapshot vs. the KineBench registry",
  computed="site_task_snapshot")

# --- verification chain ---------------------------------------------------------
E("kdop", "26-DOP", "hand1", "26-direction outer", unit="k",
  ctx="discrete-orientation-polytope hulls (26 face directions)")
E("hand1_hull_verts", "48 vertices", "hand1", unit="vertices", ctx="hand1 vertices per hull part",
  computed="hand1_hull_verts")
E("hand1_faces", "297018 faces", "hand1", "297 018 STL faces", unit="faces",
  ctx="hand1 hand-chain STL faces certified inside their R14 hulls", rpt="r14-hand1")
E("hand1_r14_worst", "\u22120.029433 mm", "hand1", "-0.029433", "\u22120.029433", "0.029433",
  unit="mm", ctx="hand1 R14 worst signed distance")
E("hand1_fn", "0 FN", "hand1", "0 FN", "0 false negative", "false negatives: 0",
  "zero false negative", unit="poses", ctx="hand1 hull false negatives")
E("tk1_fasteners", "730 fasteners", "tk1", unit="fasteners", ctx="tk1 fasteners on the robot",
  computed="tk1_fasteners")
E("dog1_hexes", "118953 hexes", "dog1", "118953", "118,953", unit="elements",
  ctx="dog1 FEA hexahedra (largest mesh)")
E("dog1_gate_limit", "0.800 mm", "dog1", "0.800 mm", "0.8 mm", unit="mm",
  ctx="dog1 carrier deflection gate")
E("hand1_washer_stress", "28.44", "hand1", "28.44", unit="MPa",
  ctx="hand1 stacked-washer bearing stress")
E("hand1_washer_cap", "45.0 MPa", "hand1", "45.0 MPa", "45 MPa", unit="MPa",
  ctx="hand1 PETG bearing allowable")
E("hand1_diff_lines", "6696/6696", "hand1", "6696/6696", "6696", unit="lines",
  ctx="hand1 firmware/twin differential replay")
E("hand1_asan", "930/930", "hand1", "930/930", "930 passed", unit="tests",
  ctx="hand1 ASan/UBSan sanitizer tests")
E("glove1_replies", "421456/421456", "glove1", "421456/421456", "421456", "421,456",
  unit="replies", ctx="glove1 fuzzed protocol replies matching the twin")
E("glove1_quant", "9330688", "glove1", "9330688", "9,330,688", unit="checks",
  ctx="glove1 quantization checks")
E("glove1_mutants", "48/50", "glove1", "48 of 50", unit="mutants",
  ctx="glove1 hand-written safety mutants killed (one survivor provably equivalent)",
  rpt="r32-glove1-firmware-app")
E("dog1_trot_ss", "0.4417 m/s", ("dog1", "site"), "0.4417", unit="m/s",
  ctx="dog1 FIL trot travel speed of the site motion clip (clip from dog1@55c53c0, uniform "
      "travel removed); not a hardware speed")
E("tk1_walk_eval", "600 s", "tk1", "continuous walk of 600 s", unit="s",
  ctx="tk1 tools.walk_eval --long continuous walk without a trip")
E("tk1_overload", "0.00", "tk1", "overload 0.00", "0.00 overload", "overload: 0.00",
  "overload=0.00", unit="fraction", ctx="tk1 walk_eval overload fraction")
E("tk1_seeds", "3100 seeds", "tk1", "`3,100` randomized", unit="seeds",
  ctx="tk1 chaos-monitor multi-fault traces", rpt="r21-tk1-power-bom-docs")
E("tk1_ticks", "1178000 ticks", "tk1", "1178000", "1,178,000", unit="ticks",
  ctx="tk1 chaos-monitor ticks")
E("tk1_violations", "0 violations", "tk1", "0 invariant violations", unit="violations",
  ctx="tk1 chaos-monitor invariant violations", rpt="r21-tk1-power-bom-docs")
E("hand1_stagger", "224-tick", "hand1", "CHANNEL_PHASE_STEP", "224-tick", unit="ticks",
  ctx="hand1 PCA9685 per-channel phase step")
E("hand1_poison", "60 ms", "hand1", "STALL_TIMEOUT_MS = 60", unit="ms",
  ctx="hand1 ReplyTx USB-stall timeout: queued replies are dropped after 60 ms with no byte "
      "accepted by the host (firmware/serial_tx.hpp)")
E("glove1_release", "120 ms", "glove1", "RELEASE_TIME_MS 120", unit="ms",
  ctx="glove1 worst-case torque release")
E("dog1_resyncs", "20000/20000", "dog1", "20000/20000", "20,000/20,000", "20000 resync",
  unit="resyncs", ctx="dog1 frame resynchronizations")
E("kb_pass", "21/21", "tk1", "21/21", unit="checks", ctx="KineBench validate --seeds 3")
E("kb_seer", "3/6", "tk1", "3/6", unit="tasks", ctx="KineBench scripted seer agent")
E("kb_llm", "no paid-API LLM runs", "tk1", "paid-API LLM runs", unit="",
  ctx="live paid-API LLM runs are outside the verified scope", rpt="kinebench")
E("face_warn", "0 warnings/errors", "tk1", "0 warnings/errors", unit="count",
  ctx="TK1Face iOS SDK typecheck under Swift 5 and Swift 6", rpt="kinebench-ios")
E("site_smells", "0 smells", "site", "0 LLM UI smells found", unit="count",
  ctx="site UI-smell lint (13 UI files scanned)", rpt="site-site-full")
E("dog1_fil_rate", "1 kHz", "dog1", "1 ms timestep, which matches the 1 kHz", unit="Hz",
  ctx="dog1 firmware-in-the-loop rate (1 ms MuJoCo timestep)")

# --- collision hulls ------------------------------------------------------------
E("hand1_r13_vert", "\u22120.0297", "hand1", "vertex_max=-0.0297", unit="mm",
  ctx="hand1 R13 wrist_hand_mount worst hull-vertex signed distance (vertex-only check)",
  rpt="r13-hand1")
E("hand1_r13_sampled", "+0.6033", "hand1", "0.6033", unit="mm",
  ctx="hand1 R13 wrist_hand_mount worst sampled-face signed distance (40-edge / 30-grid)")
E("hand1_r13_faces", "524 faces", "hand1", "outside the union: 524", unit="faces",
  ctx="hand1 wrist_hand_mount faces with sampled points outside the R13 hulls", rpt="r13-hand1")
E("hand1_uncovered", "0 uncovered", "hand1", "100% of vertices, edges, and triangle interiors",
  unit="faces", ctx="hand1 faces outside the R14 hulls (exact polygon subtraction)", rpt="r14-hand1")
E("glove1_m_ring", "0.5618", "glove1", "0.5618", unit="mm", ctx="glove1 M ring_link1 clearance")
E("glove1_m_index", "0.6452", "glove1", "0.6452", unit="mm", ctx="glove1 M index_link2 clearance")
E("glove1_l_index", "1.9938", "glove1", "1.9938", unit="mm", ctx="glove1 L index_link2 clearance")
E("glove1_pinch_m", "61.5\u00b0", "glove1", "61.20 <= 61.5", unit="deg",
  ctx="glove1 M thumb_mcp pinch onset bound", rpt="glove1-cad")
E("glove1_pinch_l", "61.0\u00b0", "glove1", "60.70 <= 61.0", unit="deg",
  ctx="glove1 L thumb_mcp pinch onset bound", rpt="glove1-cad")
E("glove1_pinch_clearance", "2.0 mm", "glove1", "PINCH_CLEARANCE = 2.0", unit="mm",
  ctx="glove1 PINCH_CLEARANCE: no glove part closer than this to a finger it is not strapped to",
  path="cad/parameters.py")

# --- parity patterns ------------------------------------------------------------
E("dog1_flash", "85624 B", "dog1", "85624", "85,624", unit="B", ctx="dog1 Teensy firmware flash")
E("dog1_warnings", "0 warnings", "dog1", "0 warnings", "zero warnings", "-Werror", unit="count",
  ctx="dog1 firmware compiler warnings")
E("dog1_trot_avg", "0.43 m/s", "dog1", "0.43 m/s", "0.43", unit="m/s",
  ctx="dog1 average FIL trot speed")
E("dog1_trot_window", "15 s", "dog1", "15 s", "15-s", "15.0 s", unit="s",
  ctx="dog1 FIL trot averaging window")
E("dog1_kp", "80 N\u00b7m/rad", "dog1", "80 N\u00b7m/rad", "80 Nm/rad", "kp=80", "KP = 80", unit="N\u00b7m/rad",
  ctx="dog1 joint stiffness in the FIL run")
E("hand1_flash", "68540 B", "hand1", "68540", "68,540", unit="B", ctx="hand1 RP2040 firmware flash")
E("hand1_sram", "15736 B", "hand1", "15736", "15,736", unit="B", ctx="hand1 RP2040 static RAM")
E("hand1_diff_split", "8 \u00d7 837", "hand1", "8 x 837 lines", unit="lines",
  ctx="hand1 replay split (8 seeds of 837 lines)")
E("hand1_rollover", "2312-line", "hand1", "2,312-line", unit="lines",
  ctx="hand1 rollover fuzz script")
E("hand1_pytest", "321/321", "hand1", "321/321", "321 passed", unit="tests", ctx="hand1 pytest")
E("glove1_flash", "28896 B", "glove1", "28896", "28,896", unit="B", ctx="glove1 firmware flash")
E("glove1_ram", "7604 B", "glove1", "7604", "7,604", unit="B", ctx="glove1 firmware RAM")
E("glove1_scripts", "3300 scripts", "glove1", "seeds 300-3299", unit="scripts",
  ctx="glove1 differential replay scripts: seeds 0-299 at -O0 and 300-3299 at -O2",
  rpt="r32-glove1-firmware-app")
E("glove1_pytest", "216/216", "glove1", "216/216", "216 passed", unit="tests", ctx="glove1 pytest")

# --- timing ladders ---------------------------------------------------------------
E("tk1_mut_b", "20/20", "tk1", "20/20 targeted `Monitor` mutants killed", unit="mutants",
  ctx="tk1 targeted Monitor mutants killed at R21", rpt="r21-tk1-power-bom-docs")
E("hand1_pullup", "1.0 k\u03a9", "hand1", "1.0 k", "1k pull", "1 k\u03a9", "1kΩ", unit="ohm",
  ctx="hand1 OE pull-up resistor")
E("hand1_channels", "all 18", "hand1", "all 18 channels written before `OE` goes `LOW`",
  unit="channels", ctx="hand1 servo channels written before OE is released",
  rpt="hand1-firmware-app")
E("hand1_offtick", "3872 < 4096", "hand1", "3872", unit="ticks",
  ctx="hand1 channel 15 turn-off tick vs. the 12-bit period")
E("hand1_replytx", "4096-byte", "hand1", "4096-byte", "4096 B", "4096", unit="B",
  ctx="hand1 ReplyTx ring buffer")
E("glove1_timeout", "100 ms", "glove1", "LINK_TIMEOUT_MS 100", unit="ms",
  ctx="glove1 link timeout")
E("glove1_release_calc", "100 ms + 2 \u00d7 10 ms", "glove1", "LINK_TIMEOUT_MS + 2 * CONTROL_PERIOD_MS",
  "LINK_TIMEOUT_MS 100", "CONTROL_PERIOD_MS = 10", unit="ms",
  ctx="glove1 release bound = link timeout + 2 control periods", need_all=True)
E("glove1_release_le", "\u2264 120 ms", "glove1", "RELEASE_TIME_MS 120", unit="ms",
  ctx="glove1 worst-case torque release")
E("glove1_enable", "3.5 s", "glove1", "ENABLE_TIMEOUT_S = 3.5", unit="s",
  ctx="glove1 host app wait for the Enable reply (app/link.py ENABLE_TIMEOUT_S, R33 be72db4); "
      "not a firmware safety window")
E("glove1_worn_ma", "155 mA", "glove1", "155 mA", "155", unit="mA", ctx="glove1 worn current cap")
E("glove1_worn_n", "11.1 N", "glove1", "11.1 N", "11.1", unit="N", ctx="glove1 worn force at cap")
E("glove1_pct", "8%", "glove1", "8%", "8 %", unit="%", ctx="worn force as a share of 140 N")
E("glove1_ref_n", "140 N", "glove1", "140 N", unit="N", ctx="reference force")
E("glove1_bench_ma", "318 mA", "glove1", "318 mA", "318", unit="mA", ctx="glove1 bench current cap")
E("glove1_bench_n", "15.9 N", "glove1", "15.9 N", "15.9", unit="N", ctx="glove1 bench force at cap")
E("glove1_r33_scores", "10/10/8", "glove1", unit="score", ctx="council R33 seat scores at be72db4",
  computed="scores_glove1_r33", printed=False)
E("dog1_ack_bits", "8-bit", "dog1", "8-bit", "uint8_t", unit="bit", ctx="dog1 causal ack counter")
E("dog1_fuzz_seeds", "3000-seed", "dog1", "default seeds 0..1999, stress seeds 0..999",
  unit="seeds", ctx="dog1 bridge fuzz: default seeds 0..1999 plus stress seeds 0..999",
  rpt="r31-dog1")
E("dog1_fuzz_viol", "0 violations", "dog1", "0 violations", unit="violations",
  ctx="dog1 protocol fuzz violations")
E("dog1_r31_scores", "8/7/8", "dog1", unit="score", ctx="council R31 seat scores at 3471847",
  computed="scores_dog1_r31", printed=False)
E("tk1_violations_tl", "0 violations", "tk1", "0 invariant violations", unit="violations",
  ctx="tk1 chaos-monitor invariant violations", rpt="r21-tk1-power-bom-docs")
# per-link watchdog windows (the code constants each lane is drawn from)
E("tk1_cmd_timeout", "50 ms", "tk1", "command_timeout: float = 0.050", unit="ms",
  ctx="tk1 Supervisor command timeout: no fresh command for this long and the robot is damped "
      "(lowlevel/safety.py Limits)", path="lowlevel/safety.py")
E("tk1_act_watchdog", "100 ms", "tk1", "actuator_watchdog: float = 0.100", unit="ms",
  ctx="tk1 per-actuator CAN watchdog: an actuator drops to reset mode on its own only if the "
      "daemon stops sending altogether", path="lowlevel/safety.py")
E("tk1_query_after", "2.2 s", "tk1", "battery_query_after: float = 2.2", unit="s",
  ctx="tk1 power-board silence after which the board is asked for its status",
  path="lowlevel/safety.py")
E("tk1_battery_timeout", "3.0 s", "tk1", "battery_timeout: float = 3.0", unit="s",
  ctx="tk1 power-board silence after which the battery rules count as blind and the robot is "
      "damped", path="lowlevel/safety.py")
E("hand1_cmd_timeout", "300 ms", "hand1", "COMMAND_TIMEOUT_MS 300", unit="ms",
  ctx="hand1 command timeout: no accepted command while enabled and every output goes off "
      "until the next Enable", path="firmware/config.h")
E("hand1_watchdog", "1000 ms", "hand1", "WATCHDOG_MS 1000", unit="ms",
  ctx="hand1 RP2040 hardware watchdog: resets a hung loop (E3)", path="firmware/config.h")
E("glove1_servo_wd", "100 ms", "glove1", "SERVO_BUS_WATCHDOG_MS 100", unit="ms",
  ctx="glove1 servo bus watchdog: each servo stops by itself if the controller goes quiet "
      "(written in 20 ms units)", path="firmware/config.h")
E("dog1_driver_wd", "100 ms", "dog1", "DRIVER_WATCHDOG_S = 0.1", unit="ms",
  ctx="dog1 driver watchdog: each driver goes idle 0.1 s after the last frame addressed to it "
      "(D38)", path="cad/parameters.py")
E("dog1_feedback", "200 ms", "dog1", "DRIVER_FEEDBACK_TIMEOUT_MS = 200", unit="ms",
  ctx="dog1 driver feedback timeout: a missing heartbeat or encoder reading faults DriverSilent "
      "and e-stops every driver", path="cad/parameters.py")
E("dog1_cmd_timeout", "300 ms", "dog1", "COMMAND_TIMEOUT_MS = 300", unit="ms",
  ctx="dog1 command timeout: no Pi command for this long and the Teensy holds stance (Holding)",
  path="cad/parameters.py")
E("dog1_restart_gap", "1000 ms", "dog1", "DRIVER_RESTART_GAP_MS = 1000", unit="ms",
  ctx="dog1 driver restart gap: a heartbeat gap this long loses the driver's turn (TurnLost, "
      "D51; cleared only by a Teensy restart)", path="cad/parameters.py")

# --- tier matrix --------------------------------------------------------------------
E("seats_tk1", "187", "tk1", unit="seats", ctx="council seats, tk1", computed="seats_tk1")
E("seats_hand1", "134", "hand1", unit="seats", ctx="council seats, hand1", computed="seats_hand1")
E("seats_glove1", "128", "glove1", unit="seats", ctx="council seats, glove1",
  computed="seats_glove1")
E("seats_dog1", "119", "dog1", unit="seats", ctx="council seats, dog1", computed="seats_dog1")
E("seats_rb", "29", "robotics-builds", unit="seats", ctx="council seats, robotics-builds",
  computed="seats_rb")
E("seats_site", "9", "site", unit="seats", ctx="council seats, site", computed="seats_site")
E("seats_total", "606", "tk1", unit="seats", ctx="council seats, all repositories",
  computed="seats_total")

# --- margin forest ------------------------------------------------------------------
E("glove1_neck_range", "187.92\u2013479.37 MPa", "glove1", "187.92", "479.37", unit="MPa",
  ctx="glove1 PETG carriage-neck stress range", need_all=True)
E("glove1_petg_cap", "45 MPa", "glove1", "45 MPa", unit="MPa", ctx="glove1 PETG allowable")
E("glove1_neck_ratio", "4.18\u201310.65\u00d7", "glove1", unit="ratio",
  ctx="glove1 carriage-neck demand/capacity",
  derived=[("glove1_neck_range", 0, "glove1_petg_cap", 0),
           ("glove1_neck_range", 1, "glove1_petg_cap", 0)])
E("tk1_slip_limit", "14.0 N\u00b7m", "tk1", "14.0 N", "14.0", unit="N\u00b7m",
  ctx="tk1 L14/W03 actuator torque limit")
E("tk1_slip_friction", "8.10 N\u00b7m", "tk1", "8.10 N", "8.10", unit="N\u00b7m",
  ctx="tk1 capped-adapter friction capacity")
E("tk1_slip_ratio", "1.73\u00d7", "tk1", unit="ratio", ctx="tk1 slip demand/capacity",
  derived=[("tk1_slip_limit", 0, "tk1_slip_friction", 0)])
E("dog1_bearing_range", "1057.7\u20131461.2 N", "dog1", "1057.7", "1461.2", unit="N",
  ctx="dog1 front 6801 bearing load range", need_all=True)
E("dog1_bearing_cap", "915 N", "dog1", "915 N", "915", unit="N", ctx="dog1 6801 SKF rating")
E("dog1_bearing_ratio", "1.16\u20131.60\u00d7", "dog1", unit="ratio",
  ctx="dog1 bearing demand/capacity",
  derived=[("dog1_bearing_range", 0, "dog1_bearing_cap", 0),
           ("dog1_bearing_range", 1, "dog1_bearing_cap", 0)])
E("tk1_hip", "13.28 \u2192 12.48 N\u00b7m", "tk1", "13.28", "12.48", unit="N\u00b7m",
  ctx="tk1 right hip roll demand before and after the clamp", need_all=True)
E("tk1_hip_cap", "13.00 N\u00b7m", "tk1", "13.00 N", "13.0 N", "13 N\u00b7m", unit="N\u00b7m",
  ctx="tk1 right hip roll capacity")
E("tk1_hip_ratio", "1.022 \u2192 0.960", "tk1", unit="ratio",
  ctx="tk1 right hip roll demand/capacity before and after the clamp",
  derived=[("tk1_hip", 0, "tk1_hip_cap", 0), ("tk1_hip", 1, "tk1_hip_cap", 0)])
E("hand1_washer_stress_mpa", "28.44 MPa", "hand1", "28.44", unit="MPa",
  ctx="hand1 stacked-washer bearing stress")
E("hand1_washer_ratio", "0.632\u00d7", "hand1", unit="ratio", ctx="hand1 washer demand/capacity",
  derived=[("hand1_washer_stress_mpa", 0, "hand1_washer_cap", 0)])

# ---------------------------------------------------------------------------
# numbers the Paper 04 prose states that no pinned commit or audit report
# supports. None of them is printed in a figure; they are listed in
# data/provenance_summary.json under "not_printed" for the authors.
# ---------------------------------------------------------------------------
NOT_PRINTED = [
    ("hand1_poses", "10392", "hand1 self-collision poses: in no pinned commit or audit report"),
    ("hand1_r13_exact", "0.610", "R13 exact worst signed distance: only the sampled +0.6033 mm "
     "(524 faces) is in the R13 report; the 0.610 mm in tests/test_loads.py is a rope diameter"),
    ("rb_bom_bytes", "33362", "#bom-data store size: no tracked blob of that size at the pins"),
    ("rb_savings", "323.80", "robotics-builds savings: in no pinned commit or audit report"),
    ("glove1_cpp_mutants", "24/24", "the reports give 23/23 non-equivalent C++ mutants at R31 "
     "(M_CPP_1..24 with M_CPP_22 provably equivalent) and 20/20 at R32"),
    ("tk1_mut_a", "20/21", "only 20/20 targeted Monitor mutants (R21) is in the reports"),
    ("q_holds", "owner holds", "Q-hold counts per repository are not printed: strict-xfail "
     "decorator calls differ by pin (tk1 4 at 744e8cc0, one parametrized over RS02/RS06, and 5 "
     "at eaddb6e1 and a48b3d02; hand1 0; glove1 8 at 3239eae and 4 at be72db4; dog1 12 at "
     "27fecef, one parametrized over the joints, and 6 at 3471847; robotics-builds 0) and "
     "hand1's holds are documented owner decisions, so the tier matrix shows Q flags without "
     "counts; the per-cell basis is in data/tier_matrix.json"),
    ("site_smell_files", "14", "the R3 site reports scan 13 UI files (0 smells)"),
    ("tk1_decimals", "6 decimals", "no pinned test compares the 32 link inertials to 6 decimals; "
     "tests/test_mass.py compares the inertials.json total with the CAD mass at abs=1e-4 kg"),
    ("hand1_r13_vertex", "-0.0294$", "the paper gives the R13 vertex-only worst signed distance as "
     "-0.0294 mm; the R13 report gives vertex_max -0.0297 mm on wrist_hand_mount (every other "
     "link <= -0.0295 mm); -0.0294 mm (-0.029433 mm) is the R14 worst vertex. The figure prints "
     "the R13 value"),
]


# ---------------------------------------------------------------------------
# figures
# ---------------------------------------------------------------------------
FIGURES = {
    "ecosystem_hero": dict(
        ids=["tk1_dof", "tk1_mass", "hand1_dof", "hand1_passive", "glove1_dof", "dog1_dof",
             "dog1_capstan", "dog1_cad_mass", "teleop_angles", "teleop_dofs", "teleop_tests",
             "kb_tasks", "mcp_tools", "rb_builds", "rb_pytest", "site_16bit"],
        names=[], structural=[]),
    "artifact_graph": dict(
        ids=["tk1_unique", "tk1_parts", "tk1_inertials_bytes", "tk1_links",
             "tk1_poses", "hand1_stls", "hand1_hulls", "hand1_guide_pages", "hand1_svgs",
             "hand1_stl_repro", "hand1_coverage", "hand1_overflows", "glove1_stream",
             "teleop_dofs_adj", "teleop_zero", "teleop_tests", "dog1_stls", "dog1_cad_mass",
             "dog1_sim_mass", "dog1_stl_repro", "dog1_gates", "rb_specs", "rb_cad_bins",
             "rb_pytest", "tk1_hip_pre", "site_16bit", "site_bins",
             "site_robots", "site_playwright", "site_task_snapshot"],
        names=["RFC 1952"], structural=[]),
    "verification_chain": dict(
        ids=["kdop", "dog1_fil_rate", "mcp_tools", "hand1_hulls", "hand1_hull_verts",
             "hand1_faces", "hand1_r14_worst", "hand1_fn", "tk1_poses_adj",
             "tk1_fasteners", "tk1_parts", "dog1_hexes", "dog1_gates", "dog1_gate_limit",
             "hand1_washer_stress", "hand1_washer_cap", "hand1_diff_lines", "hand1_asan",
             "glove1_replies", "glove1_quant", "glove1_mutants", "dog1_trot_ss",
             "tk1_walk_eval", "tk1_overload", "tk1_seeds", "tk1_ticks", "tk1_violations",
             "hand1_stagger", "hand1_poison", "glove1_release", "dog1_resyncs", "kb_tasks",
             "kb_pass", "kb_seer", "kb_llm", "face_warn", "rb_pytest",
             "hand1_overflows", "hand1_svgs", "site_playwright", "site_smells"],
        names=["Swift 5 & 6"], structural=[]),
    "collision_hulls": dict(
        ids=["hand1_r13_vert", "hand1_r13_sampled", "hand1_r13_faces",
             "hand1_r14_worst", "hand1_uncovered", "hand1_faces", "hand1_coverage",
             "glove1_m_ring", "glove1_m_index", "glove1_l_index", "glove1_pinch_m",
             "glove1_pinch_l", "glove1_pinch_clearance", "tk1_parts", "tk1_poses",
             "tk1_links"],
        names=[], structural=[]),
    "parity_patterns": dict(
        ids=["dog1_flash", "dog1_warnings", "dog1_fil_rate", "dog1_trot_avg",
             "dog1_trot_window", "dog1_trot_ss", "dog1_kp", "hand1_flash", "hand1_sram",
             "hand1_diff_lines", "hand1_diff_split", "hand1_asan", "hand1_rollover",
             "hand1_pytest", "glove1_flash", "glove1_ram", "glove1_replies", "glove1_scripts",
             "glove1_quant", "glove1_mutants", "glove1_pytest"],
        names=[], structural=[]),
    "timing_ladders": dict(
        ids=["tk1_seeds", "tk1_ticks", "tk1_violations_tl", "tk1_mut_b",
             "hand1_pullup", "hand1_channels", "hand1_stagger", "hand1_offtick",
             "hand1_replytx", "hand1_poison", "glove1_timeout", "glove1_release_calc",
             "glove1_release_le", "glove1_enable", "glove1_worn_ma", "glove1_worn_n",
             "glove1_pct", "glove1_ref_n", "glove1_bench_ma", "glove1_bench_n",
             "glove1_r33_scores", "dog1_ack_bits", "dog1_resyncs", "dog1_fuzz_seeds",
             "dog1_fuzz_viol", "dog1_r31_scores", "tk1_cmd_timeout", "tk1_act_watchdog",
             "tk1_query_after", "tk1_battery_timeout", "hand1_cmd_timeout", "hand1_watchdog",
             "glove1_servo_wd", "dog1_driver_wd", "dog1_feedback", "dog1_cmd_timeout",
             "dog1_restart_gap"],
        names=["3471847", "channel 15"], structural=["1"]),
    "tier_matrix": dict(
        ids=["seats_tk1", "seats_hand1", "seats_glove1", "seats_dog1", "seats_rb",
             "seats_site", "seats_total"],
        names=[], structural=[]),
    "margin_forest": dict(
        ids=["glove1_neck_range", "glove1_petg_cap", "glove1_neck_ratio", "tk1_slip_limit",
             "tk1_slip_friction", "tk1_slip_ratio", "dog1_bearing_range", "dog1_bearing_cap",
             "dog1_bearing_ratio", "tk1_hip", "tk1_hip_cap", "tk1_hip_ratio",
             "hand1_washer_stress_mpa", "hand1_washer_cap", "hand1_washer_ratio",
             "hand1_r14_worst", "hand1_uncovered", "hand1_faces"],
        names=[], structural=[]),
}


# ---------------------------------------------------------------------------
# tier matrix: categorical cells (no numbers are printed from these strings)
# ---------------------------------------------------------------------------
def _cell(tier: str, basis: str, q: str | None = None) -> dict:
    return {"tier": tier, "basis": basis, "q": q is not None, "q_basis": q}


_NONE = "no kernel of this stage in the repository (Table 4 platform lists)"
TIER = {
    "repos": ["tk1", "hand1", "glove1", "dog1", "robotics-builds", "site"],
    "stages": {"S1": "collision", "S2": "mechanics", "S3": "parity", "S4": "fail-closed",
               "S5": "embodied", "S6": "audit & web"},
    "tiers": {"H": "physical hardware measurement",
              "Q": "quarantined hold (strict xfail or owner hold)",
              "M": "quantitative deterministic or simulation check",
              "V": "static structural or schema audit"},
    "hardware": {"tier": "H", "value": "empty", "basis": "no part of any robot has been ordered, "
                 "printed or assembled, so no cell holds a physical measurement"},
    "cells": {
        "tk1": {
            "S1": _cell("M", "OCCT B-Rep cad.check sweep, 88 parts x 138 poses (robot@744e8cc0)",
                        "robot@744e8cc0 tests/test_neon_2026_12_hardware_cad.py:223 strict xfail "
                        "(D7, pack strap slots)"),
            "S2": _cell("M", "VDI 2230 bolted-joint and ISO 2768-1 step checks "
                        "(tests/test_audit_20261207_cad.py, robot@744e8cc0)",
                        "robot@744e8cc0 tests/test_actuator_interfaces.py:110 strict xfail over the "
                        "RS02 and RS06 output-thread depths; "
                        "tests/test_neon_2026_12_hardware_cad.py:197 strict xfail (D8, ankle-block "
                        "countersinks)"),
            "S3": _cell("M", "SafeRobot -> RobotIO over one Hardware interface (sim.world.SimRobot "
                        "on MuJoCo, lowlevel.real.RealHardware on SocketCAN and serial ports); "
                        "walk_eval overload check (robot@744e8cc0)"),
            "S4": _cell("M", "3100 chaos seeds, 1178000 ticks, 0 violations; 20/20 Monitor "
                        "mutants (R21)",
                        "robot@744e8cc0 tests/test_neon_2026_12_hardware_power.py:71 strict xfail "
                        "(C5, servo-feed fuse breaking capacity)"),
            "S5": _cell("M", "KineBench 7 tasks, 21/21 validate --seeds 3 (robot@a48b3d02)"),
            "S6": _cell("V", "static BOM and stale-text audits (tests/test_bom.py, "
                        "tests/test_stale_text.py, robot@744e8cc0)"),
        },
        "hand1": {
            "S1": _cell("M", "26-DOP hulls; R14 exact polygon subtraction, 0 uncovered of 297018 "
                        "faces (tkhand@764b939)",
                        "owner decision C21, yaw eyelet-lug rub "
                        "(reports/fix-hand1-firmware-app.md:29); junction-board fit, owner's call "
                        "(tkhand@764b939 docs/wiring.md:133)"),
            "S2": _cell("M", "stacked-washer bearing 28.44 MPa vs 45.0 MPa; tendon loads "
                        "(tests/test_loads.py, tkhand@764b939)",
                        "owner decision 4 / M16-1, J16-J18 trim headroom "
                        "(reports/audit-hand1-firmware-app.md:296), J18 forearm_roll with no spare "
                        "travel (reports/fix-hand1-cad-guide.md:27)"),
            "S3": _cell("M", "6696/6696 bit-exact replay lines, 930/930 ASan/UBSan, 321/321 pytest "
                        "(tkhand@764b939)"),
            "S4": _cell("M", "1.0 kΩ OE pull-up through boot, 224-tick phase stagger, 60 ms "
                        "ReplyTx USB-stall timeout, 300 ms command timeout, 1000 ms RP2040 "
                        "watchdog (tkhand@764b939)"),
            "S5": _cell("-", _NONE),
            "S6": _cell("M", "73-page build guide measured in Chrome: 0/73 page overflows, 194 SVGs "
                        "(tkhand@764b939)"),
        },
        "glove1": {
            "S1": _cell("M", "FCL and primal-dual rod QP pinch clearance on the M/L stand-ins "
                        "(cad/check.py, glove1@3239eae)",
                        "glove1@3239eae strict xfails tests/test_audit_20261207_cad.py:933 (CAD-4), "
                        ":1069 (CAD-5), :1093 (CAD-10); tests/test_cad.py:402, "
                        "tests/test_clash.py:337 and :348 (M23)"),
            "S2": _cell("M", "carriage-neck stress and stud-wall checks "
                        "(tests/test_audit_20261207_cad.py, glove1@3239eae)",
                        "glove1@3239eae strict xfails tests/test_audit_20261207_cad.py:887 (CAD-1, "
                        "carriage neck) and tests/test_cad.py:409 (C24, stud wall)"),
            "S3": _cell("M", "421456/421456 fuzz replies, 9330688 quantization checks, 48/50 "
                        "mutants, 216/216 pytest (glove1@be72db4)"),
            "S4": _cell("M", "100 ms link timeout, release <= 120 ms, 100 ms servo bus "
                        "watchdog; 3.5 s host wait for the Enable reply (glove1@be72db4)"),
            "S5": _cell("-", _NONE),
            "S6": _cell("V", "static BOM and docs audits (tests/test_bom.py, tests/test_docs.py, "
                        "glove1@3239eae)"),
        },
        "dog1": {
            "S1": _cell("M", "drum, rope and assembly clearance checks (tests/test_cad.py, "
                        "tests/test_clash.py, dog1@27fecef)",
                        "strict xfails dog1@27fecef tests/test_cad.py:194 (dog1@3471847 :191; "
                        "D55, rope crosses the rim's inner corner) and "
                        "tests/test_audit_20261207_cad.py:714 (D36/D47, motor and small-drum "
                        "assembly clearance)"),
            "S2": _cell("M", "Wilson Q6 finite elements and PDAS / L-BFGS-B bore-slip contact "
                        "(dog1@27fecef)",
                        "strict xfails dog1@27fecef tests/test_audit_20261207_cad.py:1148 (front "
                        "6801 bearing), :1172 (hip-block washer pads), :1188 (unkeyed M4 hip "
                        "shear slip), :1616 (small-drum bearings), :1650 (small-drum fatigue); "
                        "tests/test_rope_travel.py:26 (D47, parametrized over the joints)"),
            "S3": _cell("M", "firmware C++ sources (kinematics, joint guard, gait, sensing) built "
                        "as a host library (sim/firmware_lib.py, -std=c++17) for the 1 kHz FIL "
                        "MuJoCo trot (dog1@27fecef)",
                        "strict xfail dog1@27fecef tests/test_firmware.py:1335 (dog1@3471847 "
                        ":1429; M24, stride plus balance shift exceeds the joint workspace)"),
            "S4": _cell("M", "SLIP + CRC-16 resync 20000/20000, 3000-seed bridge fuzz with 0 "
                        "violations (dog1@3471847)",
                        "strict xfail dog1@27fecef tests/test_cad.py:57 (dog1@3471847 :55; D53, "
                        "unfused positive lead to the fuse)"),
            "S5": _cell("-", _NONE),
            "S6": _cell("V", "static BOM schema and manifest audits (tests/test_bom.py, "
                        "tests/test_manifest.py, dog1@27fecef)",
                        "strict xfails tests/test_bom.py:22 and :59 at dog1@27fecef and "
                        "dog1@3471847 (D46, BOM over budget)"),
        },
        "robotics-builds": dict(
            {s: _cell("-", _NONE) for s in ("S1", "S2", "S3", "S4", "S5")},
            S6=_cell("M", "989/989 pytest, 0 strict xfails (robotics-builds@177f532)")),
        "site": dict(
            {s: _cell("-", _NONE) for s in ("S1", "S2", "S3", "S4", "S5")},
            S6=_cell("M", "23/23 Playwright, 16-bit mesh quantization (site@65bfe3f); 3 gaps "
                     "tracked for merge, not holds")),
    },
}
FIGURES["tier_matrix"].update(TIER)
PASS_THROUGH = ("repos", "stages", "tiers", "hardware", "cells")


# ---------------------------------------------------------------------------
# search engines
# ---------------------------------------------------------------------------
def _path_rank(p: str) -> int:
    ext = os.path.splitext(p)[1].lower()
    return 0 if ext in CODE_EXT else (1 if ext in {".md", ".rst", ".tex", ".html", ".astro"} else 2)


class GitIndex:
    """One ``git grep -F`` per (repository, pin) for every needle at once."""

    def __init__(self, needles_by_repo: dict[str, set[str]]):
        self.hits: dict[tuple[str, str], list[tuple]] = {}
        for repo, needles in needles_by_repo.items():
            needles = sorted(n for n in needles if n)
            if not needles:
                continue
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt",
                                             delete=False) as fh:
                fh.write("\n".join(needles) + "\n")
                patfile = fh.name
            try:
                for pi, pin in enumerate(REPOS[repo][1]):
                    sha = full(repo, pin)
                    out = subprocess.run(
                        ["git", "-C", str(PROJECTS / REPOS[repo][0]), "grep", "-z", "-n", "-I",
                         "-F", "-f", patfile, sha, "--", ".", *SKIP_PATHS],
                        capture_output=True).stdout
                    for rec in out.split(b"\n"):
                        parts = rec.split(b"\0")
                        if len(parts) < 3:
                            continue
                        path = parts[0].decode("utf-8", "replace").split(":", 1)[1]
                        lineno = int(parts[1])
                        content = b"\0".join(parts[2:])
                        text = content.decode("utf-8", "replace")
                        for nd in needles:
                            if nd in text:
                                self.hits.setdefault((repo, nd), []).append(
                                    (pi, _path_rank(path), path, lineno, pin, content))
            finally:
                os.unlink(patfile)

    def find(self, repo: str, needle: str, path: str | None = None):
        cand = self.hits.get((repo, needle), [])
        if path:
            cand = [c for c in cand if path in c[2]]
        if not cand:
            return None
        pi, _r, p, ln, pin, content = min(cand, key=lambda c: c[:4])
        return gitref(repo, pin, p, line=ln, line_sha256=sha256(content),
                      excerpt=scrub(content.decode("utf-8", "replace"), needle=needle),
                      needle=needle, other_hits=len(cand) - 1)


class ReportIndex:
    def __init__(self):
        self.files = []
        for f in sorted(REPORTS.iterdir()):
            if f.is_file() and f.suffix == ".md":
                b = f.read_bytes()
                self.files.append((f.name, b.decode("utf-8", "replace"), sha256(b)))

    @staticmethod
    def redact(name: str) -> str:
        stem, ext = os.path.splitext(name)
        parts = stem.split("-")
        if parts[-1] in SEATS:
            parts[-1] = "{seat}"
        return "-".join(parts) + ext

    def find(self, repos, needle: str, rpt: str | None = None):
        toks = set().union(*(REPORT_TOKENS[r] for r in repos))
        order = ([f for f in self.files if toks & set(f[0][:-3].split("-"))] +
                 [f for f in self.files if not toks & set(f[0][:-3].split("-"))])
        for name, text, fsha in order:
            if rpt and rpt not in name:
                continue
            k = text.find(needle)
            if k < 0:
                continue
            ln = text.count("\n", 0, k) + 1
            line = text.splitlines()[ln - 1]
            return {"file": "reports/" + self.redact(name), "file_sha256": fsha, "line": ln,
                    "line_sha256": sha256(line.encode("utf-8")),
                    "excerpt": scrub(line, needle=needle), "needle": needle}
        return None


class PaperIndex:
    def __init__(self):
        self.lines = []
        for f in sorted(SECTIONS.glob("*.tex")):
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
                self.lines.append((f"sections/{f.name}", i, line))

    def find(self, needle: str):
        for f, i, line in self.lines:
            if needle in line:
                return {"file": f, "line": i, "line_sha256": sha256(line.encode("utf-8"))}
        return None

    def find_loose(self, needle: str):
        """Like ``find`` but on lines with ``\\num{..}`` / ``\\SI{..}`` unwrapped."""
        for f, i, line in self.lines:
            norm = re.sub(r"\\(?:num|SI)\{([^}]*)\}(?:\{[^}]*\})?", r"\1", line)
            if needle in norm:
                return {"file": f, "line": i, "line_sha256": sha256(line.encode("utf-8"))}
        return None


def paper_needles(e) -> list[str]:
    if e["pn"]:
        return [e["pn"]]
    toks = tokens(e["text"])
    toks = sorted(toks, key=lambda t: (-len(t.replace("/", "").replace(".", "")), t))
    out = []
    for t in toks:
        for part in re.split(r"[/:]", t):
            if part and part not in out:
                out.append(part)
    return out


def check_value(e, got) -> None:
    vals = values(e["text"])
    decs = decimals(e["text"])
    if isinstance(got, (list, tuple)):
        want = [round(float(g), d) for g, d in zip(got, decs)]
        if sorted(want) != sorted(vals[: len(want)]):
            raise AssertionError(f"{e['id']}: computed {got} does not match text {e['text']!r}")
        return
    if round(float(got), decs[0]) != vals[0]:
        raise AssertionError(f"{e['id']}: computed {got} does not match text {e['text']!r}")


def resolve(e, gi: GitIndex, ri: ReportIndex, pi: PaperIndex, resolved: dict) -> dict:
    repos = e["repo"] if isinstance(e["repo"], tuple) else (e["repo"],)
    vals = values(e["text"])
    rec = {"id": e["id"], "text": e["text"], "value": vals[0] if vals else None,
           "values": vals, "unit": e["unit"], "repo": "+".join(repos), "context": e["ctx"],
           "printed": e["printed"]}
    src = None
    if e["computed"]:
        got, info = COMPUTED[e["computed"]]()
        if e["computed"] == "site_task_snapshot":
            got = info["values"]
        check_value(e, got)
        src = {"kind": "computed", "result": got, **info}
    elif e["derived"]:
        outs, parts = [], []
        for num_id, ni, den_id, di in e["derived"]:
            a = resolved[num_id]["values"][ni]
            b = resolved[den_id]["values"][di]
            outs.append(a / b)
            parts.append(f"{resolved[num_id]['values'][ni]:g} / {resolved[den_id]['values'][di]:g}")
        decs = decimals(e["text"])
        want = [round(o, d) for o, d in zip(outs, decs)]
        if want != vals[: len(want)]:
            raise AssertionError(f"{e['id']}: derived {outs} does not round to {e['text']!r}")
        src = {"kind": "derived", "expr": parts, "from": sorted({d[0] for d in e["derived"]} |
                                                                  {d[2] for d in e["derived"]}),
               "exact": [round(o, 6) for o in outs]}
    else:
        groups = [[n] for n in e["needles"]] if e["need_all"] else [e["needles"]]
        found_all = []
        for grp in groups:
            hit = None
            for nd in grp:
                for r in repos:
                    hit = gi.find(r, nd, e["path"])
                    if hit:
                        hit = {"kind": "git", **hit}
                        break
                if hit:
                    break
            if not hit:
                for nd in grp:
                    hit = ri.find(repos, nd, e["rpt"])
                    if hit:
                        hit = {"kind": "report", **hit}
                        break
            found_all.append(hit)
        if all(found_all):
            src = found_all[0] if len(found_all) == 1 else {"kind": "multi", "parts": found_all}
    paper = None
    for nd in paper_needles(e):
        paper = pi.find(nd)
        if paper:
            break
    rec["source"] = src
    rec["paper"] = paper
    rec["paper_only"] = src is None
    if src is None and paper is None:
        raise AssertionError(f"{e['id']}: no source at all for {e['text']!r}")
    return rec


def main(argv: list[str]) -> int:
    probe = "--probe" in argv
    needles_by_repo: dict[str, set[str]] = {}
    for e in POOL.values():
        repos = e["repo"] if isinstance(e["repo"], tuple) else (e["repo"],)
        for r in repos:
            needles_by_repo.setdefault(r, set()).update(e["needles"])
    gi = GitIndex(needles_by_repo)
    ri = ReportIndex()
    pi = PaperIndex()
    resolved: dict[str, dict] = {}
    order = [k for k, e in POOL.items() if not e["derived"]] + \
            [k for k, e in POOL.items() if e["derived"]]
    for k in order:
        resolved[k] = resolve(POOL[k], gi, ri, pi, resolved)
    if probe:
        for k in POOL:
            r = resolved[k]
            s = r["source"]
            if s is None:
                where = "PAPER-ONLY " + (f"{r['paper']['file']}:{r['paper']['line']}" if r["paper"] else "")
                ex = ""
            elif s["kind"] == "git":
                where = f"git {s['repo']}@{s['commit'][:8]}:{s['path']}:{s['line']} (+{s['other_hits']})"
                ex = s["excerpt"]
            elif s["kind"] == "report":
                where = f"rpt {s['file']}:{s['line']}"
                ex = s["excerpt"]
            elif s["kind"] == "multi":
                where = "multi " + " | ".join(
                    (f"{p['kind']} {p.get('path', p.get('file'))}:{p['line']}") for p in s["parts"])
                ex = " || ".join(p["excerpt"][:70] for p in s["parts"])
            else:
                where = s["kind"]
                ex = str(s.get("result", s.get("expr")))
            print(f"{k:24s} {r['text']!r:28s} {where}\n{'':26s}{ex[:150]}")
        return 0
    write_outputs(resolved, ri, pi)
    return 0


def write_outputs(resolved: dict, ri: ReportIndex, pi: PaperIndex) -> None:
    DATA.mkdir(exist_ok=True)
    rows, linfo = ledger_rows()
    tsv = ["row\tround\trepo\tslice\tsha\tscore\tverdict\tcritical\tmajor\tminor"]
    for r in rows:
        tsv.append("\t".join(str(r[k]) for k in ("row", "round", "repo", "slice", "sha", "score",
                                                 "verdict", "critical", "major", "minor")))
    (DATA / "council_seats_606.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
    pins = {r: {"dir": d, "pins": {p: full(r, p) for p in ps}} for r, (d, ps) in REPOS.items()}
    for stem, spec in FIGURES.items():
        doc = {"schema": SCHEMA, "figure": stem, "names": spec["names"],
               "structural_tokens": spec["structural"],
               "numbers": [resolved[i] for i in spec["ids"]]}
        doc.update({k: spec[k] for k in PASS_THROUGH if k in spec})
        (DATA / f"{stem}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n",
                                           encoding="utf-8")
    kinds: dict[str, int] = {}
    paper_only = []
    for k, r in resolved.items():
        kind = r["source"]["kind"] if r["source"] else "paper"
        kinds[kind] = kinds.get(kind, 0) + 1
        if r["paper_only"]:
            paper_only.append({"id": k, "text": r["text"], "paper": r["paper"]})
    summary = {"schema": SCHEMA, "entries": len(resolved), "by_source": dict(sorted(kinds.items())),
               "paper_only": paper_only,
               "not_printed": [{"id": i, "paper_text": t, "reason": why,
                                "paper": pi.find_loose(t)} for i, t, why in NOT_PRINTED],
               "ledger": dict(linfo, table="data/council_seats_606.tsv"),
               "report_files_indexed": len(ri.files), "pins": pins,
               "figures": {s: len(v["ids"]) for s, v in FIGURES.items()}}
    (DATA / "provenance_summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"froze {len(resolved)} entries for {len(FIGURES)} figures; sources {kinds}; "
          f"paper-only {len(paper_only)}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

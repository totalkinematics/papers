"""Figure 2 of tk2026p11: the single-source CAD pipeline, its two proximity engines and the search oracles.

A block diagram drawn in matplotlib, so the paper includes a PDF like every
other figure. The rubric (visual_rubric.md A3) asks for TikZ diagrams; the
sidecar notes flag this.

No count in a box is typed in. Each one is read from the glove1 revision trees
at their pinned commits:
  * manifest rows, print quantities and STL files from stl/ (R10, R11, R12);
  * module imports, test constants, parametrisations and decorators from cad/
    and tests/, by regex and ast (R11 and R12);
  * hand joints, sizes and the thumb-swivel default from each revision's own
    cad package (a probe subprocess, one revision per process);
  * the test collection of R11 and R12 (pytest --collect-only on a temporary
    copy of each tree; the trees themselves are never written).
Each value goes to figures/data/fig02_counts.json with file:line@commit
provenance, the method and a verified flag. Statements in the paper sections
that the trees contradict, or that this script cannot check, are listed there.

Run from the paper folder, with P11_REV_ROOT and TK_FONT_DIR set:
    python3 -B figures/scripts/fig02_pipeline.py [--no-collect]
--no-collect skips the pytest collection; the hold count is then unverified.
"""
import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402

# Headless backend: the macosx default truncates figure sizes to whole pixels at figure.dpi.
matplotlib.use("Agg")
import p11common as pc  # noqa: E402

STEM = "fig_cad_verification_pipeline_and_oracles"
DATA = pc.DATADIR / "fig02_counts.json"
SECTIONS = pc.PAPERDIR / "sections"
REVS = ("r10", "r11", "r12")
CODE_REVS = ("r11", "r12")
COLLECT_REVS = REVS  # R10 is collected too, to see which revision a 249 + 10 suite would match
BASE = "r11"  # the independently reviewed baseline the paper cites
MARK = "@@fig02-probe@@"

SOLVERS = ("_segment_box_gap", "_cylinder_box_gap", "_segment_z_cyl_gap", "_cylinder_z_cyl_gap")
CLOSED_FORM = ("segment_gap", "point_gap")
NEIGHBOUR_TEST = "test_neighbor_finger_abduction_toward_flexed_finger_clears_pinch_clearance"
KIN_DEFS = ("servo_angles", "hand_angles", "_two_link", "_inverse_two_link", "_on_circle")
ROW_FORMATS = (
    ("bbox to 0.01 mm", r'"bbox_x": f"\{bb\.xlen:\.2f\}"'),
    ("volume to 1 mm3", r'"volume_mm3": f"\{shape\.Volume\(\):\.0f\}"'),
    ("mass to 0.1 g", r'"mass_g": f"\{shape\.Volume\(\) \* DENSITY\[material\]:\.1f\}"'),
)
BYTE_RX = r"hashlib|sha256|md5|filecmp|read_bytes|\.digest\("
SOLVER_TOKENS = (
    ("certified primal-dual", r"certified primal-dual"),
    ("L-BFGS-B", r'method="L-BFGS-B"'),
    ("FISTA", r"FISTA"),
    ("separating axis", r"separating-axis"),
)
CHECK_TOKENS = (  # (box, label, regex, flags) searched over tests/*.py
    ("witness", "exact R10 witness test", r"Exact [A-Z]+-R10-1", 0),
    ("witness", "exact smooth B-Rep overlap", r"exact smooth B-Rep overlap", 0),
    ("witness", "exact gap-helper test", r"^def test_exact_\w+", 0),
    ("pinned", "regression pin", r"regression pin", 0),
    ("pinned", "pins documented", r"pins documented", 0),
    ("pinned", "regex-pinned", r"regex-pinned", 0),
    ("revert", "revert-killer", r"revert-killer", re.I),
)
CLAIMS = (  # (key, regex over the lines of sections/*.tex)
    ("byte_for_byte_gate", r"byte-for-byte"),
    ("zero_byte_mismatches", r"zero byte mismatches"),
    ("bit_for_bit_identical", r"bit-for-bit identical"),
    ("stl_counts", r"26 STLs at R11"),
    ("total_prints", r"44 (?:total )?prints"),
    ("passed_249", r"(?<![\d.])249(?![\d.])"),
    ("ten_strict_xfail", r"\\num\{10\}~strict expected failures|ten open holds"),
    ("six_gates", r"six automated repository gates"),
    ("zero_failures", r"\\num\{0\}~failures"),
    ("exclusively_inside_rod_gaps", r"exclusively inside"),
    ("python_fcl", r"python-fcl"),
    ("outward_circumscribed", r"outward-circumscribed"),
    ("two_disjoint_engines", r"[Tt]wo disjoint proximity engines"),
    ("uncovered_r11_minima", r"uncovered the R11 minima"),
)

# drawing constants, in points (1 data unit = 1 pt)
W_IN = 6.5
FS, FS_HEAD = 7.0, 8.0
PITCH, PADX, PADY = 8.6, 3.5, 3.0
INDENT, TRUNK_DX = 12.0, 5.0
GAP_V, GAP_V_MAX = 6.0, 18.0
GAP_MIN, GAP_MAX = 13.0, 20.0
ML, MR, RBUS = 1.5, 1.5, 8.0
TOP, FOOT = 17.0, 14.0
LW_BOX, LW_ACCENT, LW_CONN = 0.6, 0.8, 0.6
ARROW = "->,head_length=3.0,head_width=1.5"
ACCENT_FILL = "#" + pc.tk.TK_SEQUENTIAL_STOPS[1]  # first step of the house white-to-cobalt map


# --------------------------------------------------------------------------- probe (one revision per process)
def probe(rev):
    """Hand joints, sizes and the thumb-swivel default from the revision's own cad package."""
    import inspect
    R = pc.use_revision(rev)
    K, P, C = R.K, R.P, R.C
    sig = inspect.signature(C.Scene.thumb_swivel_band)
    out = {
        "rev": rev, "commit": R.commit,
        "hand_names": list(K.HAND_NAMES), "sizes": list(P.SIZES), "fingers": list(P.FINGERS),
        "n_phi_default": sig.parameters["n_phi"].default,
        "pinch_clearance_mm": float(P.PINCH_CLEARANCE),
        "scene_methods": sorted(m for m in ("pinch", "clashes", "inter_finger_rod_gaps", "feasible", "admissible",
                                            "thumb_swivel_band") if callable(getattr(C.Scene, m, None))),
    }
    print(MARK)
    print(json.dumps(out))


def run_probe(rev):
    res = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--probe", rev],
                         capture_output=True, text=True)
    if res.returncode != 0 or MARK not in res.stdout:
        sys.stderr.write(res.stderr[-4000:])
        raise SystemExit("probe failed for %s" % rev)
    return json.loads(res.stdout.split(MARK, 1)[1])


# --------------------------------------------------------------------------- source provenance
_SRC, _AST = {}, {}


def src_lines(rev, relpath):
    key = (rev, relpath)
    if key not in _SRC:
        _SRC[key] = (pc.rev_root(rev) / relpath).read_text(encoding="utf-8").splitlines()
    return _SRC[key]


def tree(rev, relpath):
    key = (rev, relpath)
    if key not in _AST:
        _AST[key] = ast.parse("\n".join(src_lines(rev, relpath)) + "\n")
    return _AST[key]


def at(rev, relpath, line, end=None):
    span = "%d" % line if end in (None, line) else "%d-%d" % (line, end)
    return "%s:%s@%s" % (relpath, span, pc.SHORT[rev])


def grep(rev, relpath, rx, flags=0, lo=1, hi=None):
    """1-based numbers of the lines in [lo, hi] that match rx."""
    lines = src_lines(rev, relpath)
    hi = len(lines) if hi is None else min(hi, len(lines))
    r = re.compile(rx, flags)
    return [i + 1 for i in range(lo - 1, hi) if r.search(lines[i])]


def need(rev, relpath, rx, flags=0, lo=1, hi=None):
    hits = grep(rev, relpath, rx, flags, lo, hi)
    if not hits:
        raise SystemExit("%s: %r not found in %s (lines %d-%s)" % (rev, rx, relpath, lo, hi or "end"))
    return hits[0]


def pv(rev, relpath, rx, flags=0, lo=1, hi=None):
    return at(rev, relpath, need(rev, relpath, rx, flags, lo, hi))


def body(rev, relpath, node):
    lines = src_lines(rev, relpath)
    return "\n".join(lines[node.lineno - 1:node.end_lineno])


def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def module_assign(t, name):
    for node in t.body:
        if isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id == name for x in node.targets):
            return node
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            return node
    return None


def find_def(t, name, cls=None):
    nodes = t.body
    if cls is not None:
        c = next((n for n in t.body if isinstance(n, ast.ClassDef) and n.name == cls), None)
        nodes = c.body if c is not None else []
    return next((n for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name), None)


def deco_calls(fn, suffix):
    return [d for d in fn.decorator_list if isinstance(d, ast.Call) and dotted(d.func).endswith(suffix)]


def parametrized_over(t, argname, values):
    """(function, decorator) of the module-level test parametrized as parametrize(argname, values)."""
    for fn in t.body:
        if isinstance(fn, ast.FunctionDef):
            for d in deco_calls(fn, "mark.parametrize"):
                if (len(d.args) >= 2 and isinstance(d.args[0], ast.Constant) and d.args[0].value == argname
                        and dotted(d.args[1]) == values):
                    return fn, d
    return None, None


def first_call(node, name):
    return next((n for n in ast.walk(node) if isinstance(n, ast.Call) and dotted(n.func) == name), None)


def range_loops(node):
    """[(line, n)] for every `for ... in range(<int literal>)` inside node, in line order."""
    out = []
    for n in ast.walk(node):
        if (isinstance(n, ast.For) and isinstance(n.iter, ast.Call) and dotted(n.iter.func) == "range"
                and len(n.iter.args) == 1 and isinstance(n.iter.args[0], ast.Constant)):
            out.append((n.lineno, n.iter.args[0].value))
    return sorted(out)


def calls_by_scope(t, names):
    """{name: [{scope, outer, line}]} for every call to a bare or attribute name in `names`."""
    out, stack = {}, []

    class V(ast.NodeVisitor):
        def visit_ClassDef(self, n):
            stack.append(n.name)
            self.generic_visit(n)
            stack.pop()

        def visit_FunctionDef(self, n):
            stack.append(n.name)
            self.generic_visit(n)
            stack.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Call(self, n):
            f = n.func
            nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
            if nm in names:
                out.setdefault(nm, []).append({"scope": ".".join(stack) or "<module>",
                                               "outer": stack[0] if stack else "<module>", "line": n.lineno})
            self.generic_visit(n)

    V().visit(t)
    return out


def scope2(scope):
    return ".".join(scope.split(".")[:2])


# --------------------------------------------------------------------------- measurements
def manifest(rev):
    root = pc.rev_root(rev)
    path = root / "stl" / "manifest.csv"
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    files = sorted(p.name for p in (root / "stl").glob("*.stl"))
    return {"rows": len(rows), "stl_files": len(files), "rows_match_files": files == sorted(r["file"] for r in rows),
            "prints": sum(int(r["qty"]) for r in rows), "header": at(rev, "stl/manifest.csv", 1),
            "rows_at": at(rev, "stl/manifest.csv", 2, len(rows) + 1), "sha256": pc.sha256(path)}


def code_facts(rev, pr):
    """Everything the boxes say about one revision, with file:line@commit provenance."""
    root = pc.rev_root(rev)
    tests = sorted(p.relative_to(root).as_posix() for p in (root / "tests").glob("*.py"))
    CK, TC, TK = "cad/check.py", "tests/test_clash.py", "tests/test_cad.py"
    F = {"tests": tests}

    # build column
    F["parameter_imports"] = [pv(rev, rp, r"^from cad import parameters as P\b") for rp in (
        "cad/parts.py", "cad/kinematics.py", "cad/assembly.py", CK, "cad/build_all.py", "firmware/gen_config.py")]
    F["cadquery"] = [pv(rev, "cad/parts.py", r"^import cadquery as cq\b"),
                     pv(rev, "cad/build_all.py", r"cq\.exporters\.export\(")]
    fn = find_def(tree(rev, TK), "test_stls_are_what_the_source_builds")
    if fn is None:
        raise SystemExit("%s: test_stls_are_what_the_source_builds not found" % rev)
    F["stl_gate"] = {
        "test": at(rev, TK, fn.lineno, fn.end_lineno),
        "row_comparison": pv(rev, TK, r'assert fresh\[row\["part"\]\] == row', lo=fn.lineno, hi=fn.end_lineno),
        "row_formats": {k: pv(rev, "cad/build_all.py", rx) for k, rx in ROW_FORMATS},
        "committed_mesh_check": pv(rev, TK, r'mesh\.volume == pytest\.approx\(float\(row\["volume_mm3"\]\), rel=0\.02\)'),
        "byte_comparisons": [at(rev, rp, n) for rp in tests + ["cad/build_all.py"] for n in grep(rev, rp, BYTE_RX)],
    }
    F["kinematics"] = {nm: pv(rev, "cad/kinematics.py", r"^def %s\(" % nm) for nm in KIN_DEFS}
    F["hand_names_def"] = pv(rev, "cad/kinematics.py", r"^HAND_NAMES\s*=")
    F["firmware"] = {
        "docstring": pv(rev, "firmware/gen_config.py", r'^"""Generate firmware/config\.h from cad/parameters\.py'),
        "output": pv(rev, "firmware/gen_config.py", r'^OUT = Path\(__file__\)\.with_name\("config\.h"\)'),
        "check_test": pv(rev, "tests/test_firmware.py", r'"gen_config\.py"\), "--check"'),
    }

    # scene
    t_clash = tree(rev, TC)
    fx = find_def(t_clash, "scene")
    deco = deco_calls(fx, "fixture") if fx is not None else []
    kw = {k.arg: k.value for k in deco[0].keywords} if deco else {}
    if not (deco and "params" in kw and dotted(kw["params"]) == "P.SIZES"
            and getattr(kw.get("scope"), "value", None) == "module"):
        raise SystemExit("%s: the scene fixture is not module-scoped over P.SIZES" % rev)
    F["scene"] = {
        "class": pv(rev, CK, r"^class Scene\b"),
        "stl_load": pv(rev, CK, r'STL_DIR\s*/\s*f"\{\w+\.shape\}\.stl"'),
        "fixture": at(rev, TC, deco[0].lineno),
        "fixture_returns": pv(rev, TC, r"return check\.Scene\(request\.param\)", lo=fx.lineno, hi=fx.end_lineno),
        "sizes": pr["sizes"], "sizes_def": pv(rev, "cad/parameters.py", r"^SIZES\s*="),
    }

    # engines
    t_check = tree(rev, CK)
    calls = calls_by_scope(t_check, set(SOLVERS) | set(CLOSED_FORM) | {"CollisionManager", "inter_finger_rod_gaps"})

    def scopes(name, skip=()):
        return sorted({scope2(e["scope"]) for e in calls.get(name, []) if e["outer"] not in skip})

    sites = sorted((e["line"], e["scope"], nm) for nm in SOLVERS for e in calls.get(nm, []) if e["outer"] not in SOLVERS)
    solver_scopes = sorted({scope2(s) for _, s, _ in sites})
    cyl = find_def(t_check, "_cylinder_box_gap")
    uses = {}
    for meth in ("Scene.pinch", "Scene.clashes", "Scene.inter_finger_rod_gaps"):
        uses[meth] = sorted({nm for nm, es in calls.items() for e in es if scope2(e["scope"]) == meth})
    test_calls = [at(rev, rp, n) for rp in tests for n in grep(rev, rp, r"\.(%s)\(" % "|".join(SOLVERS))]
    F["engine1"] = {
        "python_fcl_dependency": pv(rev, "pyproject.toml", r'"python-fcl'),
        "collision_manager_first": at(rev, CK, min(e["line"] for e in calls["CollisionManager"])),
        "collision_manager_scopes": scopes("CollisionManager"),
        "proxies": [at(rev, CK, n) for n in grep(rev, CK, r"^def _circumscribed_\w+\(")],
        "proxy_rationale": pv(rev, "docs/decisions.md", r"circumscribed spheres, cylinders and hand capsules"),
        "pinch": pv(rev, CK, r"^    def pinch\("),
        "clashes": pv(rev, CK, r"^    def clashes\("),
        "closed_form_gap_scopes": sorted({scope2(e["scope"]) for nm in CLOSED_FORM for e in calls.get(nm, [])
                                          if e["outer"] not in CLOSED_FORM}),
    }
    F["engine2"] = {
        "solvers": {nm: pv(rev, CK, r"^def %s\(" % nm) for nm in SOLVERS},
        "methods": {k: pv(rev, CK, rx, lo=cyl.lineno, hi=cyl.end_lineno) for k, rx in SOLVER_TOKENS},
        "call_sites": ["%s in %s" % (at(rev, CK, n), s) for n, s, _ in sites],
        "call_scopes": solver_scopes,
        "exclusive_to_inter_finger_rod_gaps": solver_scopes == ["Scene.inter_finger_rod_gaps"],
        "rod_gaps_called_inside_check_py": scopes("inter_finger_rod_gaps"),
        "primitives_called_by": uses,
        "direct_test_calls": {"count": len(test_calls), "first": test_calls[:6]},
    }

    # search oracles
    s = module_assign(t_clash, "SAMPLES")
    if s is None or not isinstance(s.value, ast.Constant):
        raise SystemExit("%s: SAMPLES is not an int literal in %s" % (rev, TC))
    jfn, jdeco = parametrized_over(t_clash, "joint", "K.HAND_NAMES")
    gfn, gdeco = parametrized_over(t_clash, "grasp", "GRASPS")
    gnode = module_assign(t_clash, "GRASPS")
    if jfn is None or gfn is None or gnode is None or not isinstance(gnode.value, ast.Dict):
        raise SystemExit("%s: joint sweep, grasp test or GRASPS dict not found" % rev)
    keys = [k.value for k in gnode.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
    if len(keys) != len(gnode.value.keys):
        raise SystemExit("%s: GRASPS has keys that are not string literals" % rev)
    rfn = find_def(t_clash, "test_random_poses_are_clear")
    seed = first_call(rfn, "random.Random")
    loops = range_loops(rfn)
    kept = re.search(r"kept\s*>=\s*(\d+)", body(rev, TC, rfn))
    if seed is None or not loops or kept is None:
        raise SystemExit("%s: test_random_poses_are_clear changed shape" % rev)
    tsb = find_def(t_check, "thumb_swivel_band", cls="Scene")
    kwo = {a.arg: (a, d) for a, d in zip(tsb.args.kwonlyargs, tsb.args.kw_defaults)}
    a_phi, d_phi = kwo["n_phi"]
    users, overrides = [], []
    for rp in tests:
        for n in ast.walk(tree(rev, rp)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "thumb_swivel_band":
                users.append((rp, n.lineno))
                for k in n.keywords:
                    if k.arg == "n_phi":
                        overrides.append({"at": at(rev, rp, n.lineno), "n_phi": ast.unparse(k.value)})
    users.sort()
    F["oracles"] = {
        "samples": {"value": s.value.value, "at": at(rev, TC, s.lineno)},
        "joint_sweep": {"test": jfn.name, "parametrize": at(rev, TC, jdeco.lineno),
                        "uses_samples": pv(rev, TC, r"np\.linspace\(lo, hi, SAMPLES\)", lo=jfn.lineno, hi=jfn.end_lineno),
                        "hand_joints": len(pr["hand_names"]), "hand_names": pr["hand_names"]},
        "grasps": {"value": len(keys), "keys": keys, "at": at(rev, TC, gnode.lineno, gnode.end_lineno),
                   "test": gfn.name, "parametrize": at(rev, TC, gdeco.lineno)},
        "random": {"test": rfn.name, "at": at(rev, TC, rfn.lineno, rfn.end_lineno),
                   "seed": seed.args[0].value, "seed_at": at(rev, TC, seed.lineno),
                   "poses": loops[0][1], "poses_at": at(rev, TC, loops[0][0]),
                   "min_feasible_kept": int(kept.group(1)),
                   "feasible_filter": pv(rev, TC, r"scene\.feasible\(q\)", lo=rfn.lineno, hi=rfn.end_lineno)},
        "thumb_swivel": {"n_phi": d_phi.value, "at": at(rev, CK, a_phi.lineno), "def": at(rev, CK, tsb.lineno),
                         "probe_default": pr["n_phi_default"],
                         "test_calls": {"count": len(users), "first": [at(rev, rp, n) for rp, n in users[:6]]},
                         "n_phi_overrides_in_tests": overrides},
    }

    # neighbour-finger test: boundary-seeded sweeps and the (1+1)-ES
    nfn = find_def(t_clash, NEIGHBOUR_TEST)
    if nfn is None:
        raise SystemExit("%s: %s not found" % (rev, NEIGHBOUR_TEST))
    lo, hi = nfn.lineno, nfn.end_lineno
    text = body(rev, TC, nfn)
    fam = next(n for n in ast.walk(nfn) if isinstance(n, ast.Assign)
               and any(isinstance(x, ast.Name) and x.id == "families" for x in n.targets))
    bis_n = need(rev, TC, r"#.*\bbisect", lo=lo, hi=hi)
    es_n = need(rev, TC, r"#.*\(1\+1\)-ES", lo=lo, hi=hi)
    tot_n = need(rev, TC, r"assert total_kept\s*>=\s*\d+", lo=lo, hi=hi)
    nloops = range_loops(nfn)
    bis_iters = next((v for ln, v in nloops if bis_n < ln < es_n), None)
    es_iters = next((v for ln, v in nloops if es_n < ln < tot_n), None)
    starts_node = next((n for n in ast.walk(nfn) if isinstance(n, ast.For) and isinstance(n.target, ast.Tuple)
                        and isinstance(n.iter, ast.Tuple) and es_n < n.lineno < tot_n), None)
    nseed = first_call(nfn, "random.Random")
    F["neighbour"] = {
        "test": NEIGHBOUR_TEST, "at": at(rev, TC, lo, hi),
        "families": len(fam.value.elts), "families_at": at(rev, TC, fam.lineno, fam.end_lineno),
        "boundary_comment": at(rev, TC, bis_n), "bisection_steps": bis_iters,
        "flexed_abd_at_zero_and_inward_limit": [at(rev, TC, n) for n in
                                                grep(rev, TC, r"f_flex_abd=0 and inward K\.abd_range limit", lo=lo, hi=hi)],
        "min_kept_per_family": int(re.search(r"fam_kept\s*>=\s*(\d+)", text).group(1)),
        "min_kept_total": int(re.search(r"total_kept\s*>=\s*(\d+)", text).group(1)),
        "min_kept_total_at": at(rev, TC, tot_n),
        "es_comment": at(rev, TC, es_n),
        "es_multi_start_wording": bool(re.search(r"multi-start", src_lines(rev, TC)[es_n - 1], re.I)),
        "es_starts_per_family": len(starts_node.iter.elts) if starts_node is not None else 1,
        "es_starts_at": at(rev, TC, starts_node.lineno, starts_node.end_lineno) if starts_node is not None else None,
        "es_iterations": es_iters,
        "rng_seed": nseed.args[0].value if nseed is not None else None,
    }

    # checks column
    toks = {}
    for box, label, rx, flags in CHECK_TOKENS:
        hits = [at(rev, rp, n) for rp in tests for n in grep(rev, rp, rx, flags)]
        toks.setdefault(box, []).append({"token": label, "regex": rx, "case_insensitive": bool(flags & re.I),
                                         "count": len(hits), "first": hits[:6]})
    F["checks"] = toks
    F["gate"] = {"pytest_options": pv(rev, "pyproject.toml", r"^\[tool\.pytest\.ini_options\]"),
                 "testpaths": pv(rev, "pyproject.toml", r'^testpaths = \["tests"\]'),
                 "readme_holds": pv(rev, "README.md", r"each is locked by a strict xfail test")}
    return F


def xfail_sites(rev, pr):
    """Tests decorated @pytest.mark.xfail, with the items each should expand to (fixture params x parametrize)."""
    root = pc.rev_root(rev)
    out = []
    for p in sorted((root / "tests").glob("*.py")):
        rp = p.relative_to(root).as_posix()
        t = tree(rev, rp)
        fixtures = {}
        for n in ast.walk(t):
            if isinstance(n, ast.FunctionDef):
                for d in deco_calls(n, "fixture"):
                    kw = {k.arg: k.value for k in d.keywords}
                    if "params" in kw:
                        v = kw["params"]
                        fixtures[n.name] = (len(pr["sizes"]) if dotted(v) == "P.SIZES" else
                                            len(v.elts) if isinstance(v, (ast.List, ast.Tuple)) else None)
        for n in ast.walk(t):
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for d in deco_calls(n, "mark.xfail"):
                kw = {k.arg: k.value for k in d.keywords}
                mult = 1
                for a in n.args.args:
                    if a.arg in fixtures:
                        mult = None if mult is None or fixtures[a.arg] is None else mult * fixtures[a.arg]
                for pd in deco_calls(n, "mark.parametrize"):
                    vals = pd.args[1] if len(pd.args) > 1 else None
                    k = (len(pr["sizes"]) if vals is not None and dotted(vals) == "P.SIZES" else
                         len(vals.elts) if isinstance(vals, (ast.List, ast.Tuple)) else None)
                    mult = None if mult is None or k is None else mult * k
                out.append({"file": rp, "line": d.lineno, "at": at(rev, rp, d.lineno), "test": n.name,
                            "strict": isinstance(kw.get("strict"), ast.Constant) and kw["strict"].value is True,
                            "raises": dotted(kw["raises"]) if "raises" in kw else None, "expected_items": mult})
    out.sort(key=lambda r: (r["file"], r["line"]))
    for r in out:
        del r["file"], r["line"]
    return out


def skip_sites(rev):
    """Runtime pytest.skip() calls in tests/*.py and the test functions that reach them by a direct call."""
    root = pc.rev_root(rev)
    out = []
    for p in sorted((root / "tests").glob("*.py")):
        rp = p.relative_to(root).as_posix()
        funcs = [n for n in ast.walk(tree(rev, rp)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        helpers = {}
        for fn in funcs:
            hits = sorted(c.lineno for c in ast.walk(fn) if isinstance(c, ast.Call) and dotted(c.func) == "pytest.skip")
            if hits:
                helpers[fn.name] = hits
        for fn in funcs:
            if not helpers or not fn.name.startswith("test_"):
                continue
            called = {dotted(c.func) for c in ast.walk(fn) if isinstance(c, ast.Call)}
            args = {a.arg for a in fn.args.args}
            via = sorted(h for h in helpers if h == fn.name or h in called or h in args)
            if via:
                out.append({"file": rp, "test": fn.name, "via": via,
                            "skip_at": [at(rev, rp, n) for h in via for n in helpers[h]]})
    return out


def collect(rev):
    """pytest --collect-only on a temporary copy of the tree (all tests, then -m xfail)."""
    src = pc.rev_root(rev)
    tmp = Path(tempfile.mkdtemp(prefix="p11fig02_"))
    out = {"method": "pytest --collect-only -q -p no:cacheprovider on a temporary copy of the tree; "
                     "then the same with -m xfail"}
    try:
        dst = tmp / "tree"
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git", "*.pyc"))
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("PYTHONPATH", None)
        base = [sys.executable, "-B", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"]
        for key, extra in (("all", []), ("xfail", ["-m", "xfail"])):
            t0 = time.time()
            res = subprocess.run(base + extra, cwd=dst, env=env, capture_output=True, text=True, timeout=3600)
            lines = res.stdout.splitlines()
            tail = next((ln for ln in reversed(lines) if "collected" in ln or "error" in ln), "")
            m = re.search(r"(\d+)(?:/(\d+))? tests? collected", tail)
            e = re.search(r"(\d+) errors?", tail)
            ids = [ln.strip() for ln in lines if "::" in ln]
            out[key] = {"returncode": res.returncode, "selected": int(m.group(1)) if m else None,
                        "total": int(m.group(2) or m.group(1)) if m else None,
                        "errors": int(e.group(1)) if e else 0, "seconds": round(time.time() - t0, 1),
                        "node_ids_listed": len(ids)}
            if key == "xfail":
                out[key]["node_ids"] = ids
            else:
                per_file, per_test = {}, {}
                for nid in ids:
                    per_file[nid.split("::")[0]] = per_file.get(nid.split("::")[0], 0) + 1
                    test_id = nid.split("[")[0]
                    per_test[test_id] = per_test.get(test_id, 0) + 1
                out[key]["per_file"] = per_file
                out[key]["_per_test"] = per_test  # used for the skip count, not written
        out["ok"] = all(out[k]["returncode"] == 0 and out[k]["errors"] == 0 and out[k]["selected"] is not None
                        for k in ("all", "xfail"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def find_claims():
    found, shas = {}, {}
    for p in sorted(SECTIONS.glob("*.tex")):
        lines = p.read_text(encoding="utf-8").splitlines()
        for key, rx in CLAIMS:
            r = re.compile(rx)
            for i, s in enumerate(lines):
                m = r.search(s)
                if m:
                    found.setdefault(key, []).append({"at": "%s:%d" % (pc.rel(p), i + 1),
                                                      "snippet": s[max(0, m.start() - 50):m.end() + 50].strip()})
                    shas[pc.rel(p)] = pc.sha256(p)
    return found, shas


# --------------------------------------------------------------------------- the diagram
def columns(man, F, coll, sites, probes):
    """Box texts (title lines bold, detail lines regular) and the provenance of every count in them."""
    f, g = F[BASE], F["r12"]
    o, n11, n12 = f["oracles"], f["neighbour"], g["neighbour"]
    sizes = " and ".join(probes[BASE]["sizes"])
    holds = coll[BASE]["xfail"]["selected"] if coll.get(BASE, {}).get("ok") else sum(
        s["expected_items"] or 0 for s in sites[BASE] if s["strict"])
    keys = o["grasps"]["keys"]
    shown = [k for k in ("fist", "hook", "spread") if k in keys] or keys[:3]
    if man["r11"]["prints"] == man["r12"]["prints"]:
        prints = "%d prints at R11 and R12" % man["r11"]["prints"]
    else:
        prints = "%d prints at R11, %d at R12" % (man["r11"]["prints"], man["r12"]["prints"])

    def plural(n, word):
        return "%d %s%s" % (n, word, "" if n == 1 else "s")

    def box(id_, lines, prov, indent=False, style="plain", attach=False):
        return {"id": id_, "lines": lines, "provenance": prov, "indent": indent, "style": style, "attach": attach}

    n_coll = coll[BASE]["all"]["selected"] if coll.get(BASE, {}).get("ok") else None

    T, D = True, False
    A = [
        box("params", [("One parameter module", T), ("cad/parameters.py", D)], f["parameter_imports"]),
        box("parts", [("CadQuery B-Rep solids", T), ("cad/parts.py", D)], f["cadquery"], indent=True),
        box("stl_gate", [("STL manifest gate", T), ("bbox, volume and mass rows", D),
                         ("%d STLs at R11, %d at R12" % (man["r11"]["stl_files"], man["r12"]["stl_files"]), D),
                         (prints, D)],
            [f["stl_gate"]["row_comparison"]] + list(f["stl_gate"]["row_formats"].values())
            + [man["r11"]["rows_at"], man["r12"]["rows_at"]], indent=True),
        box("kin", [("Closed-form kinematics", T), ("cad/kinematics.py", D)], list(f["kinematics"].values()), indent=True),
        box("fw", [("Firmware joint table", T), ("firmware/gen_config.py", D), ("writes firmware/config.h", D)],
            list(f["firmware"].values()), indent=True),
    ]
    B = [
        box("scene", [("Conservative 3D scene", T), ("cad/check.py Scene", D), ("STLs posed by kinematics", D),
                      ("one per size: %s" % sizes, D)],
            [f["scene"]["class"], f["scene"]["stl_load"], f["scene"]["fixture"], f["scene"]["sizes_def"]]),
        box("engine1", [("Engine 1: polyhedral BVHs", T), ("python-fcl via trimesh", D), ("circumscribed proxies", D),
                        ("pinch(q), clashes(q)", D)],
            [f["engine1"]["python_fcl_dependency"], f["engine1"]["collision_manager_first"]] + f["engine1"]["proxies"]
            + [f["engine1"]["proxy_rationale"], f["engine1"]["pinch"], f["engine1"]["clashes"]], indent=True),
        box("engine2", [("Engine 2: exact solvers", T), ("primal-dual, L-BFGS-B,", D), ("FISTA, separating axis", D),
                        ("inter_finger_rod_gaps() only", D)],
            list(f["engine2"]["methods"].values()) + f["engine2"]["call_sites"], indent=True),
    ]
    C = [
        box("sweeps", [("%d joint sweeps" % o["joint_sweep"]["hand_joints"], T),
                       ("%d samples per joint" % o["samples"]["value"], D)],
            [o["joint_sweep"]["parametrize"], f["hand_names_def"], o["samples"]["at"], o["joint_sweep"]["uses_samples"]]),
        box("grasps", [("%d named grasps" % o["grasps"]["value"], T), (", ".join(shown) + ", \u2026", D)],
            [o["grasps"]["at"], o["grasps"]["parametrize"]]),
        box("random", [("%d random poses" % o["random"]["poses"], T),
                       ("seed %d, \u2265 %d feasible" % (o["random"]["seed"], o["random"]["min_feasible_kept"]), D)],
            [o["random"]["seed_at"], o["random"]["poses_at"], o["random"]["feasible_filter"]]),
        box("swivel", [("%d-point \u03c6 band" % o["thumb_swivel"]["n_phi"], T), ("thumb swivel free axis", D)],
            [o["thumb_swivel"]["at"], o["thumb_swivel"]["def"]]),
        box("boundary", [("Boundary-seeded", T), ("neighbour sweeps", T),
                         ("%d finger-pair families" % n11["families"], D), ("bisect to hand gap 0", D)],
            [n11["families_at"], n11["boundary_comment"], n12["families_at"], n12["boundary_comment"]],
            style="accent"),
        box("es", [("Multi-start", T), ("constrained (1+1)-ES", T),
                   ("R12: %s per family" % plural(n12["es_starts_per_family"], "start"), D),
                   ("R11: %s per family" % plural(n11["es_starts_per_family"], "start"), D)],
            [n12["es_comment"], n12["es_starts_at"], n11["es_comment"]], style="accent"),
    ]
    Dc = [
        box("witness", [("Exact witness", T), ("re-certification", D)],
            [h for t in f["checks"]["witness"] for h in t["first"][:2]]),
        box("pinned", [("Pinned regression", T), ("assertions", D)],
            [h for t in f["checks"]["pinned"] for h in t["first"][:2]]),
        box("revert", [("Revert-killer tests", T), ("a revert must fail", D)], f["checks"]["revert"][0]["first"]),
        box("gate", [("Test-suite gate", T), ("%d tests collected at R11" % n_coll if n_coll else "pytest", D)],
            [f["gate"]["pytest_options"], f["gate"]["testpaths"]]
            + (["pytest --collect-only on tests/@%s" % pc.SHORT[BASE]] if n_coll else [])),
        box("holds", [("%d open holds" % holds, T), ("strict xfail at R11", D)],
            [s["at"] for s in sites[BASE] if s["strict"]] + [f["gate"]["readme_holds"]], style="hold", attach=True),
    ]
    return [{"header": "Single-source build", "boxes": A}, {"header": "Scene and two engines", "boxes": B},
            {"header": "Search oracles", "boxes": C}, {"header": "Checks and gate", "boxes": Dc}]


def draw(cols, footer):
    import matplotlib.patches as mpatches
    from matplotlib.lines import Line2D
    from matplotlib.patches import FancyArrowPatch

    pc.style()
    W = 72.0 * W_IN
    fig = pc.figure(W_IN, 3.0)
    fig.set_layout_engine("none")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_axis_off()
    renderer = fig.canvas.get_renderer()

    def width_pt(s, size, weight):
        t = ax.text(0, 0, s, fontsize=size, fontweight=weight)
        w = t.get_window_extent(renderer).width * 72.0 / fig.dpi
        t.remove()
        return w

    # column widths from the text; spare width goes to the gaps (up to GAP_MAX), then to the columns
    widths = []
    for col in cols:
        w = width_pt(col["header"], FS_HEAD, "bold")
        for b in col["boxes"]:
            tw = max(width_pt(s, FS, "bold" if bold else "normal") for s, bold in b["lines"])
            w = max(w, tw + 2 * PADX + (INDENT if b["indent"] else 0.0))
        widths.append(w)
    free = W - ML - MR - RBUS - sum(widths)
    gap = min(free / 3.0, GAP_MAX)
    if gap < GAP_MIN:
        raise SystemExit("layout check failed: columns too wide, gap %.1f pt < %.1f pt" % (gap, GAP_MIN))
    widths = [w + (free - 3.0 * gap) / 4.0 for w in widths]
    xs = [ML]
    for w in widths[:-1]:
        xs.append(xs[-1] + w + gap)

    # heights: the tallest column sets the figure; the others spread out (up to GAP_V_MAX) and centre.
    # A box marked `attach` stays GAP_V below the box before it (the holds sit beside the gate).
    hts = [[len(b["lines"]) * PITCH + 2 * PADY for b in col["boxes"]] for col in cols]
    inner = max(sum(h) + GAP_V * (len(h) - 1) for h in hts)
    H = math.ceil((TOP + inner + FOOT) * 100.0 / 72.0) * 0.72  # height in whole hundredths of an inch
    H_in = H / 72.0
    fig.set_size_inches(W_IN, H_in)
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    y_top = H - TOP - 0.5 * (H - TOP - FOOT - inner)

    R = {}
    for ci, col in enumerate(cols):
        groups = []
        for b, hb in zip(col["boxes"], hts[ci]):
            if b.get("attach") and groups:
                groups[-1].append((b, hb))
            else:
                groups.append([(b, hb)])
        gh = [sum(hb for _, hb in grp) + GAP_V * (len(grp) - 1) for grp in groups]
        n = len(groups)
        g = min((inner - sum(gh)) / (n - 1), GAP_V_MAX) if n > 1 else 0.0
        y = y_top - 0.5 * (inner - sum(gh) - g * (n - 1))
        for grp in groups:
            for k, (b, hb) in enumerate(grp):
                x0 = xs[ci] + (INDENT if b["indent"] else 0.0)
                R[b["id"]] = {"x0": x0, "x1": xs[ci] + widths[ci], "y0": y - hb, "y1": y, "cy": y - hb / 2.0, "col": ci}
                y -= hb + (GAP_V if k < len(grp) - 1 else 0.0)
            y -= g

    style = {"plain": {"fc": pc.TINT, "ec": pc.SLATE, "lw": LW_BOX, "ls": "-"},
             "accent": {"fc": ACCENT_FILL, "ec": pc.PAL["cobalt"], "lw": LW_ACCENT, "ls": "-"},
             "hold": {"fc": pc.PAPER_HEX, "ec": pc.SLATE, "lw": LW_BOX, "ls": (0, (5.0, 3.0))}}
    texts = []
    for col in cols:
        for b in col["boxes"]:
            r, st = R[b["id"]], style[b["style"]]
            ax.add_patch(mpatches.Rectangle((r["x0"], r["y0"]), r["x1"] - r["x0"], r["y1"] - r["y0"], fc=st["fc"],
                                            ec=st["ec"], lw=st["lw"], ls=st["ls"], joinstyle="miter", zorder=2))
            for i, (s, bold) in enumerate(b["lines"]):
                t = ax.text(r["x0"] + PADX, r["y1"] - PADY - (i + 0.5) * PITCH, s, fontsize=FS,
                            fontweight="bold" if bold else "normal", color=pc.INK if bold else pc.SLATEDEEP,
                            ha="left", va="center", zorder=3)
                texts.append((t, b["id"]))
    for ci, col in enumerate(cols):
        texts.append((ax.text(xs[ci], H - 1.5, col["header"], fontsize=FS_HEAD, fontweight="bold", color=pc.INK,
                              ha="left", va="top", zorder=3), None))
    texts.append((ax.text(ML, 1.5, footer, fontsize=FS, color=pc.SLATEDEEP, ha="left", va="bottom", zorder=3), None))

    # connectors: axis-aligned polylines and arrows; `allowed` names the boxes a segment may touch
    segs, conns, problems = [], [], []

    def line(pts, allowed, cap="butt"):
        ax.add_line(Line2D([p[0] for p in pts], [p[1] for p in pts], color=pc.SLATEDEEP, lw=LW_CONN,
                           solid_capstyle=cap, solid_joinstyle="miter", zorder=1))
        for a, b in zip(pts, pts[1:]):
            segs.append((a, b, frozenset(allowed)))

    def arrow(p0, p1, allowed):
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 6.0:
            problems.append("arrow shorter than 6 pt into %s" % sorted(allowed))
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=ARROW, mutation_scale=1.0, lw=LW_CONN, color=pc.SLATEDEEP,
                                     shrinkA=0.0, shrinkB=0.0, joinstyle="miter", capstyle="butt", zorder=1))
        segs.append((p0, p1, frozenset(allowed)))

    def trunk(parent, children):
        p = R[parent]
        xt = p["x0"] + TRUNK_DX
        line([(xt, p["y0"]), (xt, min(R[c]["cy"] for c in children))], {parent}, cap="projecting")
        for c in children:
            arrow((xt, R[c]["cy"]), (R[c]["x0"], R[c]["cy"]), {c})
        conns.append({"kind": "trunk", "from": [parent], "to": list(children)})

    def down(a, b):
        x = R[a]["x0"] + 0.5 * (R[a]["x1"] - R[a]["x0"])
        arrow((x, R[a]["y0"]), (x, R[b]["y1"]), {a, b})
        conns.append({"kind": "arrow", "from": [a], "to": [b]})

    def bus(sources, targets, xb, into="left"):
        ys = [R[k]["cy"] for k in list(sources) + list(targets)]
        line([(xb, min(ys)), (xb, max(ys))], set(), cap="projecting")
        for s in sources:
            line([(R[s]["x1"], R[s]["cy"]), (xb, R[s]["cy"])], {s})
        for t in targets:
            edge = R[t]["x0"] if into == "left" else R[t]["x1"]
            arrow((xb, R[t]["cy"]), (edge, R[t]["cy"]), {t})
        conns.append({"kind": "bus", "from": list(sources), "to": list(targets), "x_pt": round(xb, 2)})

    ids = [[b["id"] for b in col["boxes"]] for col in cols]
    mid = [xs[i] + widths[i] + 0.5 * gap for i in range(3)]
    trunk("params", ["parts", "kin", "fw"])
    down("parts", "stl_gate")
    bus(["stl_gate", "kin"], ["scene"], mid[0])
    trunk("scene", ["engine1", "engine2"])
    bus(["engine1", "engine2"], ids[2], mid[1])
    bus(ids[2], ["witness", "pinned", "revert"], mid[2])
    bus(["witness", "pinned", "revert"], ["gate"], xs[3] + widths[3] + RBUS - 1.0, into="right")

    # layout checks: text inside its box with padding, no overlaps, connectors clear of boxes and text
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    tb = []
    for t, owner in texts:
        bb = t.get_window_extent(renderer)
        (x0, y0), (x1, y1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
        tb.append((x0, y0, x1, y1, t.get_text(), owner))

    def hit(a, b, pad=0.0):
        return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad

    def grow(r, d):
        return (r[0] - d, r[1] - d, r[2] + d, r[3] + d)

    rects = {k: (v["x0"], v["y0"], v["x1"], v["y1"]) for k, v in R.items()}
    for i, a in enumerate(tb):
        if a[0] < 1.0 or a[2] > W - 1.0 or a[1] < 1.0 or a[3] > H - 1.0:
            problems.append("text outside page: %r" % a[4])
        if a[5] is not None:
            r = rects[a[5]]
            if a[0] < r[0] + 2.5 or a[2] > r[2] - 2.5 or a[1] < r[1] + 1.5 or a[3] > r[3] - 1.5:
                problems.append("text not inside its box with padding: %r" % a[4])
        for b in tb[i + 1:]:
            if hit(a, b):
                problems.append("text overlap: %r / %r" % (a[4], b[4]))
        for k, r in rects.items():
            if k != a[5] and hit(a, r):
                problems.append("text %r on box %s" % (a[4], k))
    keys = list(rects)
    for i, k in enumerate(keys):
        r = rects[k]
        if r[0] < 1.0 or r[2] > W - 1.0 or r[1] < 1.0 or r[3] > H - 1.0:
            problems.append("box outside page: %s" % k)
        for k2 in keys[i + 1:]:
            if hit(r, rects[k2], pad=1.0):
                problems.append("boxes overlap or touch: %s / %s" % (k, k2))
    for p0, p1, allowed in segs:
        if abs(p0[0] - p1[0]) > 1e-9 and abs(p0[1] - p1[1]) > 1e-9:
            problems.append("diagonal connector %r -> %r" % (p0, p1))
        s = (min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1]))
        if s[0] < 1.0 or s[2] > W - 1.0 or s[1] < 1.0 or s[3] > H - 1.0:
            problems.append("connector outside page")
        for k, r in rects.items():
            if k in allowed:
                if hit(s, grow(r, -0.5)):
                    problems.append("connector enters its own box %s" % k)
            elif hit(s, grow(r, 0.8)):
                problems.append("connector crosses box %s" % k)
        for a in tb:
            if hit(s, grow(a[:4], 0.8)):
                problems.append("connector crosses text %r" % a[4])
    if problems:
        raise SystemExit("layout check failed:\n  " + "\n  ".join(sorted(set(problems))))
    geom = {"width_pt": W, "height_pt": round(H, 2), "column_x_pt": [round(x, 2) for x in xs],
            "column_width_pt": [round(w, 2) for w in widths], "column_gap_pt": round(gap, 2),
            "boxes": {k: {kk: round(v[kk], 2) for kk in ("x0", "y0", "x1", "y1")} for k, v in R.items()},
            "connectors": conns, "text_items": len(tb), "connector_segments": len(segs)}
    return fig, H_in, geom


# --------------------------------------------------------------------------- main
def val(value, provenance, method, verified=True, note=None, **extra):
    d = {"value": value, "provenance": provenance if isinstance(provenance, list) else [provenance],
         "method": method, "verified": verified}
    if note:
        d["note"] = note
    d.update(extra)
    return d


def main(collect_tests=True):
    probes = {rev: run_probe(rev) for rev in CODE_REVS}
    man = {rev: manifest(rev) for rev in REVS}
    F = {rev: code_facts(rev, probes[rev]) for rev in CODE_REVS}
    sites = {rev: xfail_sites(rev, probes[rev]) for rev in CODE_REVS}
    skips = {rev: skip_sites(rev) for rev in CODE_REVS}
    coll = {rev: collect(rev) for rev in COLLECT_REVS} if collect_tests else {}
    claims_found, section_shas = find_claims()
    for box_, label, rx, flags in CHECK_TOKENS:
        got = next(t for t in F[BASE]["checks"][box_] if t["token"] == label)
        if got["count"] == 0:
            raise SystemExit("%s: check token %r not found in tests/*.py" % (BASE, label))

    f11, f12 = F["r11"], F["r12"]
    o11, o12 = f11["oracles"], f12["oracles"]
    same = {
        "samples": o11["samples"]["value"] == o12["samples"]["value"],
        "hand_joints": o11["joint_sweep"]["hand_joints"] == o12["joint_sweep"]["hand_joints"],
        "grasps": o11["grasps"]["keys"] == o12["grasps"]["keys"],
        "random": (o11["random"]["seed"], o11["random"]["poses"], o11["random"]["min_feasible_kept"])
        == (o12["random"]["seed"], o12["random"]["poses"], o12["random"]["min_feasible_kept"]),
        "n_phi": o11["thumb_swivel"]["n_phi"] == o12["thumb_swivel"]["n_phi"],
        "families": f11["neighbour"]["families"] == f12["neighbour"]["families"],
        "sizes": probes["r11"]["sizes"] == probes["r12"]["sizes"],
    }
    strict = {rev: [s for s in sites[rev] if s["strict"] and s["raises"] == "AssertionError"] for rev in CODE_REVS}
    coll_ok = {rev: bool(coll.get(rev, {}).get("ok")) for rev in COLLECT_REVS}

    counts = {}
    for rev in REVS:
        m = man[rev]
        counts.setdefault("stl_files", {})[rev] = val(m["stl_files"], "stl/*.stl@%s" % pc.SHORT[rev],
                                                     "count of stl/*.stl files in the tree")
        counts.setdefault("manifest_rows", {})[rev] = val(m["rows"], m["rows_at"], "csv rows of stl/manifest.csv",
                                                         rows_match_stl_files=m["rows_match_files"])
        counts.setdefault("prints", {})[rev] = val(m["prints"], m["rows_at"], "sum of the qty column")
    for rev in CODE_REVS:
        f, o, nb = F[rev], F[rev]["oracles"], F[rev]["neighbour"]
        counts.setdefault("hand_joint_sweeps", {})[rev] = val(
            o["joint_sweep"]["hand_joints"], [o["joint_sweep"]["parametrize"], f["hand_names_def"]],
            "probe: len(K.HAND_NAMES); the sweep test is parametrized over K.HAND_NAMES", per_size=True)
        counts.setdefault("samples_per_joint", {})[rev] = val(o["samples"]["value"], [o["samples"]["at"],
                                                              o["joint_sweep"]["uses_samples"]], "ast: SAMPLES literal")
        counts.setdefault("named_grasps", {})[rev] = val(o["grasps"]["value"], [o["grasps"]["at"], o["grasps"]["parametrize"]],
                                                         "ast: string keys of the GRASPS dict", keys=o["grasps"]["keys"])
        counts.setdefault("random_poses", {})[rev] = val(o["random"]["poses"], o["random"]["poses_at"],
                                                         "ast: range() bound in test_random_poses_are_clear")
        counts.setdefault("random_seed", {})[rev] = val(o["random"]["seed"], o["random"]["seed_at"],
                                                        "ast: random.Random() argument")
        counts.setdefault("random_min_feasible_kept", {})[rev] = val(o["random"]["min_feasible_kept"], o["random"]["at"],
                                                                     "regex: kept >= N in the test body")
        counts.setdefault("thumb_swivel_phi_points", {})[rev] = val(
            o["thumb_swivel"]["n_phi"], [o["thumb_swivel"]["at"], o["thumb_swivel"]["def"]],
            "ast: keyword default of Scene.thumb_swivel_band; probe inspect.signature agrees: %s"
            % (o["thumb_swivel"]["probe_default"] == o["thumb_swivel"]["n_phi"]),
            verified=o["thumb_swivel"]["probe_default"] == o["thumb_swivel"]["n_phi"],
            n_phi_overrides_in_tests=o["thumb_swivel"]["n_phi_overrides_in_tests"])
        counts.setdefault("scene_sizes", {})[rev] = val(probes[rev]["sizes"], [f["scene"]["fixture"], f["scene"]["sizes_def"]],
                                                        "probe: P.SIZES; module fixture params=P.SIZES")
        counts.setdefault("neighbour_families", {})[rev] = val(nb["families"], nb["families_at"], "ast: len(families)")
        counts.setdefault("neighbour_bisection_steps", {})[rev] = val(nb["bisection_steps"], nb["boundary_comment"],
                                                                      "ast: range() bound after the bisection comment")
        counts.setdefault("neighbour_min_kept", {})[rev] = val(
            {"per_family": nb["min_kept_per_family"], "total": nb["min_kept_total"]}, nb["min_kept_total_at"],
            "regex: fam_kept >= N and total_kept >= N")
        counts.setdefault("es_starts_per_family", {})[rev] = val(
            nb["es_starts_per_family"], [nb["es_comment"]] + ([nb["es_starts_at"]] if nb["es_starts_at"] else []),
            "ast: tuple of seeds iterated after the (1+1)-ES comment (1 if none)",
            multi_start_wording=nb["es_multi_start_wording"])
        counts.setdefault("es_iterations", {})[rev] = val(nb["es_iterations"], nb["es_comment"],
                                                          "ast: range() bound after the (1+1)-ES comment")
        counts.setdefault("strict_xfail_tests", {})[rev] = val(
            len(strict[rev]), [s["at"] for s in strict[rev]],
            "ast: @pytest.mark.xfail(strict=True, raises=AssertionError) decorators in tests/*.py",
            sites=strict[rev], expected_items_from_ast=sum(s["expected_items"] or 0 for s in strict[rev]))
        if collect_tests:
            c = coll[rev]
            all_strict = all(s["strict"] for s in sites[rev])
            counts.setdefault("strict_xfail_items_collected", {})[rev] = val(
                c["xfail"]["selected"], "tests/@%s" % pc.SHORT[rev], c["method"] + "; every xfail site is strict: %s"
                % all_strict, verified=coll_ok[rev] and all_strict, node_ids=c["xfail"]["node_ids"])
        else:
            counts.setdefault("strict_xfail_items_collected", {})[rev] = val(
                counts["strict_xfail_tests"][rev]["expected_items_from_ast"], [s["at"] for s in strict[rev]],
                "ast estimate (fixture params x parametrize); collection skipped", verified=False)
    for rev in (COLLECT_REVS if collect_tests else ()):
        c = coll[rev]
        counts.setdefault("tests_collected", {})[rev] = val(c["all"]["selected"], "tests/@%s" % pc.SHORT[rev],
                                                            c["method"], verified=coll_ok[rev], errors=c["all"]["errors"],
                                                            per_file=c["all"]["per_file"])
        counts.setdefault("xfail_marked_items_collected", {})[rev] = val(
            c["xfail"]["selected"], "tests/@%s" % pc.SHORT[rev], c["method"] + " (marker selection, strictness not read)",
            verified=coll_ok[rev])
    holds = counts["strict_xfail_items_collected"][BASE]["value"]
    if collect_tests and coll_ok[BASE]:
        n_all = coll[BASE]["all"]["selected"]
        per_test = coll[BASE]["all"]["_per_test"]
        sk = [dict(s, collected=sum(v for k, v in per_test.items()
                                    if k.split("::")[0] == s["file"] and k.split("::")[-1] == s["test"]))
              for s in skips[BASE]]
        max_skips = sum(s["collected"] for s in sk)
        unaccounted = n_all - holds - 249
        note = ("not drawn; R11 collects %d tests, so %d strict-xfail plus 249 passed leaves %d unaccounted; "
                "pytest.skip() calls in tests/*.py can skip at most %d collected tests (%s); collected per "
                "revision: %s" % (n_all, holds, unaccounted, max_skips,
                                   ", ".join("%s %d" % (s["test"], s["collected"]) for s in sk) or "none",
                                   ", ".join("%s %s (%s xfail)" % (r.upper(), coll[r]["all"]["selected"],
                                                                   coll[r]["xfail"]["selected"]) for r in COLLECT_REVS)))
        extra = {"unaccounted": unaccounted, "max_runtime_skips": max_skips, "runtime_skip_sites": sk}
        # which subsets of the test files collect 249 + holds at R11 and hold every xfail item
        pf = coll[BASE]["all"]["per_file"]
        xfail_files = {nid.split("::")[0] for nid in coll[BASE]["xfail"]["node_ids"]}
        files, target = sorted(pf), 249 + holds
        subsets = []
        for mask in range(1 << len(files)):
            sub = [fn for i, fn in enumerate(files) if mask >> i & 1]
            if xfail_files <= set(sub) and sum(pf[fn] for fn in sub) == target:
                subsets.append({"files": sub, "other_files": {fn: pf[fn] for fn in files if fn not in sub},
                                "collected_per_revision": {r: sum(coll[r]["all"]["per_file"].get(fn, 0) for fn in sub)
                                                           for r in COLLECT_REVS}})
        short = lambda fn: fn.split("/")[-1]
        if len(subsets) == 1:
            s0 = subsets[0]
            note += ("; exactly one subset of the test files collects 249 + %d = %d at R11 and holds every xfail "
                     "item: %s (the same files collect %s); the other files collect %d (%s), so 249 passed is "
                     "consistent with a run of that subset, not of the whole suite"
                     % (holds, target, ", ".join(short(fn) for fn in s0["files"]),
                        ", ".join("%d at %s" % (n, r.upper()) for r, n in s0["collected_per_revision"].items()),
                        sum(s0["other_files"].values()),
                        ", ".join("%s %d" % (short(fn), n) for fn, n in s0["other_files"].items())))
        else:
            note += "; %d subsets of the test files collect %d at R11 with every xfail item" % (len(subsets), target)
        extra["file_subsets_matching_249_plus_holds"] = subsets
    else:
        note = "not drawn; the collection was skipped, so the remainder is unknown"
        extra = {"runtime_skip_sites": skips[BASE]}
    counts["passed_249_at_r11"] = val(249, [c["at"] for c in claims_found.get("passed_249", [])],
                                      "quoted from the paper; the suite was not run", verified=False, note=note, **extra)
    for rev in coll:
        coll[rev]["all"].pop("_per_test", None)

    # what the paper says, against the trees
    gate = f11["stl_gate"]
    e1, e2 = f11["engine1"], f11["engine2"]
    st = {
        "byte_for_byte_gate": ("contradicted", [gate["row_comparison"]] + list(gate["row_formats"].values()),
                               "the gate compares manifest rows (bbox 0.01 mm, volume 1 mm3, mass 0.1 g) with a fresh "
                               "export; no test or build step compares bytes (%d byte or hash comparisons found)"
                               % len(gate["byte_comparisons"])),
        "zero_byte_mismatches": ("contradicted", [gate["row_comparison"]], "no byte comparison exists to have zero mismatches"),
        "bit_for_bit_identical": ("verified with qualification", [f11["scene"]["stl_load"], man["r11"]["rows_at"]],
                                  "the scene loads the committed stl/<shape>.stl files, the same files the manifest lists "
                                  "for printing; that a fresh export matches them is checked only to the row precision"),
        "stl_counts": ("verified" if (man["r11"]["stl_files"], man["r12"]["stl_files"]) == (26, 30) else "contradicted",
                       [man["r11"]["rows_at"], man["r12"]["rows_at"]],
                       "%d and %d STL files; manifest rows match the files: %s, %s" % (
                           man["r11"]["stl_files"], man["r12"]["stl_files"], man["r11"]["rows_match_files"],
                           man["r12"]["rows_match_files"])),
        "total_prints": ("verified" if man["r11"]["prints"] == man["r12"]["prints"] == 44 else "contradicted",
                         [man["r11"]["rows_at"], man["r12"]["rows_at"]],
                         "qty sums %d (R10), %d (R11), %d (R12)" % (man["r10"]["prints"], man["r11"]["prints"],
                                                                     man["r12"]["prints"])),
        "passed_249": ("not verified", [], counts["passed_249_at_r11"]["note"]),
        "ten_strict_xfail": ("verified" if collect_tests and coll_ok[BASE] and holds == 10 else
                             "not verified" if not (collect_tests and coll_ok[BASE]) else "contradicted",
                             [s["at"] for s in strict[BASE]],
                             "%s collected strict-xfail items at R11 from %d decorated tests" % (holds, len(strict[BASE]))),
        "six_gates": ("not verified", [f11["gate"]["pytest_options"]],
                      "no list of six gates exists in the tree (no CI workflow; README and docs name none)"),
        "zero_failures": ("not verified", [], "the suite was not run"),
        "exclusively_inside_rod_gaps": ("verified" if e2["exclusive_to_inter_finger_rod_gaps"] else "contradicted",
                                        e2["call_sites"],
                                        "call sites in cad/check.py: %s; tests also call the solvers directly (%d lines)"
                                        % (", ".join(e2["call_scopes"]), e2["direct_test_calls"]["count"])),
        "python_fcl": ("verified", [e1["python_fcl_dependency"], e1["collision_manager_first"]],
                       "trimesh.collision.CollisionManager, which runs on python-fcl"),
        "outward_circumscribed": ("verified with qualification", e1["proxies"] + [e1["proxy_rationale"]],
                                  "servos, pushrods and hand capsules are circumscribed proxies; printed parts are the "
                                  "committed STL meshes themselves"),
        "two_disjoint_engines": ("verified with qualification" if e2["exclusive_to_inter_finger_rod_gaps"] and
                                 "Scene.inter_finger_rod_gaps" not in e1["collision_manager_scopes"] else "contradicted",
                                 e2["call_sites"],
                                 "no CollisionManager inside inter_finger_rod_gaps and no exact solver in pinch or "
                                 "clashes; both clashes and inter_finger_rod_gaps also use closed-form segment and "
                                 "point gaps (%s)" % ", ".join(e1["closed_form_gap_scopes"])),
        "uncovered_r11_minima": ("not verified", [f12["neighbour"]["es_comment"]],
                                 "needs the review history; the multi-start (1+1)-ES exists only in the R12 test suite"),
    }
    claims = [{"key": k, "found_at": claims_found.get(k, []), "status": s, "evidence": ev, "note": note}
              for k, (s, ev, note) in st.items()]

    cols = columns(man, F, coll, sites, probes)
    footer = "R11 = %s, R12 = %s (provisional)" % (pc.SHORT["r11"], pc.SHORT["r12"])
    fig, H_in, geom = draw(cols, footer)
    outs = pc.save(fig, STEM)

    import pytest as _pytest
    data = {
        "figure": STEM, "paper": pc.PAPER,
        "revisions": {rev: {"commit": pc.COMMITS[rev], "short": pc.SHORT[rev],
                            "status": "provisional" if rev == "r12" else "pinned"} for rev in REVS},
        "baseline": BASE, "latest_verified": pc.LATEST_VERIFIED,
        "counts": counts,
        "same_at_r11_and_r12": same,
        "manifest": man,
        "facts": F,
        "probes": probes,
        "collection": ({rev: {k: v for k, v in coll[rev].items()} for rev in COLLECT_REVS} if collect_tests
                       else "skipped (--no-collect)"),
        "pytest": _pytest.__version__,
        "claims": claims,
        "paper_sections_scanned": section_shas,
        "boxes": [{"id": b["id"], "column": col["header"], "style": b["style"],
                   "lines": [s for s, _ in b["lines"]], "provenance": b["provenance"]}
                  for col in cols for b in col["boxes"]],
        "drawing": {**geom, "footer": footer, "accent": pc.PAL["cobalt"], "accent_fill": ACCENT_FILL,
                    "accent_boxes": [b["id"] for col in cols for b in col["boxes"] if b["style"] == "accent"],
                    "box_fill": pc.TINT, "box_outline": pc.SLATE, "connector": pc.SLATEDEEP,
                    "arrow": ARROW, "font": "Inter", "sizes_pt": {"box": FS, "header": FS_HEAD}},
    }
    data_rel = pc.dump_json(DATA, data)

    sources = [{"repo": "glove1", "commit": pc.COMMITS["r10"], "path": rp, "sha256": pc.sha256(pc.rev_root("r10") / rp),
                "licence": "original"} for rp in ("stl/manifest.csv", "pyproject.toml")]
    for rev in CODE_REVS:
        for rp in ("stl/manifest.csv", "cad/parameters.py", "cad/parts.py", "cad/kinematics.py", "cad/assembly.py",
                   "cad/check.py", "cad/build_all.py", "firmware/gen_config.py", "tests/test_clash.py", "tests/test_cad.py",
                   "tests/test_audit_20261207_cad.py", "tests/test_firmware.py", "tests/test_mapping.py",
                   "pyproject.toml", "README.md", "docs/decisions.md"):
            sources.append({"repo": "glove1", "commit": pc.COMMITS[rev], "path": rp,
                            "sha256": pc.sha256(pc.rev_root(rev) / rp), "licence": "original"})
    numbers = {}
    for rev in REVS:
        numbers["%s_stl_files" % rev] = man[rev]["stl_files"]
        numbers["%s_prints" % rev] = man[rev]["prints"]
    for rev in CODE_REVS:
        o, nb = F[rev]["oracles"], F[rev]["neighbour"]
        numbers.update({
            "%s_hand_joint_sweeps" % rev: o["joint_sweep"]["hand_joints"],
            "%s_samples_per_joint" % rev: o["samples"]["value"],
            "%s_named_grasps" % rev: o["grasps"]["value"],
            "%s_random_poses" % rev: o["random"]["poses"],
            "%s_random_seed" % rev: o["random"]["seed"],
            "%s_thumb_swivel_phi_points" % rev: o["thumb_swivel"]["n_phi"],
            "%s_neighbour_families" % rev: nb["families"],
            "%s_es_starts_per_family" % rev: nb["es_starts_per_family"],
            "%s_strict_xfail_tests" % rev: len(strict[rev]),
            "%s_strict_xfail_items" % rev: counts["strict_xfail_items_collected"][rev]["value"],
        })
    for rev in (COLLECT_REVS if collect_tests else ()):
        numbers["%s_tests_collected" % rev] = coll[rev]["all"]["selected"]
        numbers["%s_xfail_marked_items" % rev] = coll[rev]["xfail"]["selected"]
    if "unaccounted" in counts["passed_249_at_r11"]:
        numbers["r11_tests_unaccounted_by_249_passed_plus_holds"] = counts["passed_249_at_r11"]["unaccounted"]
        numbers["r11_max_runtime_skips"] = counts["passed_249_at_r11"]["max_runtime_skips"]
        numbers["r11_file_subsets_matching_249_plus_holds"] = len(
            counts["passed_249_at_r11"]["file_subsets_matching_249_plus_holds"])
    numbers["claims_contradicted"] = sum(c["status"] == "contradicted" for c in claims)
    numbers["claims_not_verified"] = sum(c["status"] == "not verified" for c in claims)
    notes = [
        "Diagram drawn in matplotlib so the paper includes a PDF; visual_rubric.md A3 asks for TikZ diagrams.",
        "Cobalt marks only the two oracles the caption names: boundary-seeded neighbour sweeps (R11 and R12 suites) "
        "and the multi-start constrained (1+1)-ES (R12 suite; one start per family at R11).",
        "The STL gate compares each manifest row (bbox to 0.01 mm, volume to 1 mm3, mass to 0.1 g) with a fresh export "
        "(tests/test_cad.py test_stls_are_what_the_source_builds); no test compares bytes, so 'byte-for-byte' and "
        "'zero byte mismatches' in sections/03 are contradicted.",
        "%s open holds = %s strict-xfail items collected at R11 (pytest --collect-only -m xfail) from %d decorated tests."
        % (holds, holds, len(strict[BASE])),
        "The gate box gives the R11 collection count (pytest --collect-only), not a run. Not drawn: 249 passed / "
        "0 failures and 'six automated repository gates'; the suite was not run and the tree names no six gates. "
        + counts["passed_249_at_r11"]["note"][len("not drawn; "):] + ".",
        "The exact solvers are called only inside Scene.inter_finger_rod_gaps in cad/check.py; tests also call them "
        "directly as unit tests.",
        "Engine 1 meshes are the committed STLs plus circumscribed proxies for servos, pushrods and hand capsules; "
        "'outward-circumscribed' applies to the proxies.",
        "Connectors are schematic: every oracle feeds every check box through one bus.",
        "R12 (%s) is provisional; re-render at the converged commit %s (%s)." % (
            pc.SHORT["r12"], pc.LATEST_VERIFIED["commit"][:7], pc.LATEST_VERIFIED["branch"]),
    ]
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=round(H_in, 4), dpi=300, kind="diagram",
                     data=[DATA], sources=sources, numbers=numbers, notes=notes)

    print("wrote", ", ".join(outs + [data_rel, "figures/%s.json" % STEM]))
    print("height %.2f in, column gap %.1f pt, widths %s" % (H_in, geom["column_gap_pt"], geom["column_width_pt"]))
    for col in cols:
        for b in col["boxes"]:
            print("  %-9s %-7s | %s" % (b["id"], b["style"], " / ".join(s for s, _ in b["lines"])))
    for key in ("stl_files", "prints"):
        print("%-28s %s" % (key, {rev: counts[key][rev]["value"] for rev in REVS}))
    for key in ("hand_joint_sweeps", "samples_per_joint", "named_grasps", "random_poses", "random_seed",
                "random_min_feasible_kept", "thumb_swivel_phi_points", "scene_sizes", "neighbour_families",
                "neighbour_bisection_steps", "neighbour_min_kept", "es_starts_per_family", "es_iterations",
                "strict_xfail_tests", "tests_collected", "strict_xfail_items_collected"):
        if key in counts:
            print("%-28s %s" % (key, {rev: (counts[key][rev]["value"], counts[key][rev]["verified"]) for rev in counts[key]}))
    if collect_tests:
        for rev in COLLECT_REVS:
            c = coll[rev]
            print("collection %s: all %s (%.0f s), xfail %s/%s (%.0f s), ok %s" % (
                rev, c["all"]["selected"], c["all"]["seconds"], c["xfail"]["selected"], c["xfail"]["total"],
                c["xfail"]["seconds"], c["ok"]))
            for nid in c["xfail"]["node_ids"]:
                print("    ", nid)
    print("same at r11 and r12:", same)
    print("249 note:", counts["passed_249_at_r11"]["note"])
    print("engine 2 call scopes:", e2["call_scopes"], "| primitives by method:", e2["primitives_called_by"])
    for c in claims:
        print("claim %-28s %-28s %s" % (c["key"], c["status"], ", ".join(x["at"] for x in c["found_at"]) or "(not found)"))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--probe":
        probe(sys.argv[2])
    else:
        main(collect_tests="--no-collect" not in sys.argv[1:])

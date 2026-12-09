"""Freeze the robot-repository and review-record inputs of the P05 data figures into figures/data/.

Reads, never writes, the robot checkout at the pinned commit (TK_ROBOT_GEOM) and the audit scratch council table
(TK_COUNCIL_TSV). Writes only inside this paper's figures/data/. Each frozen file is recorded with the SHA-256 and the
git blob id of its source, so a later reader can check the copy against the commit.

  cd <papers repo> && TK_ROBOT_GEOM=<robot checkout at 744e8cc> TK_COUNCIL_TSV=<audit scratch council_scores.tsv> \
      python vol2-tk1-humanoid/p05-tk1-cad-vdi2230/figures/src/freeze_data.py

With the argument `fastener-geometry` it writes only data/fastener_geometry_744e8cc.json (fig02's screw-head geometry
and nut-factor constants, read from the committed modules with `ast`, never imported) and needs no TK_COUNCIL_TSV.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _common import DATA, ROBOT_COMMIT, has_workstation_path, rel, sha256  # noqa: E402

GEOM = Path(os.environ["TK_ROBOT_GEOM"]).resolve()


def git(*args: str) -> str:
    """Read-only git: --no-optional-locks keeps `git status` from refreshing (writing) the checkout's index."""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "--no-optional-locks", "-C", str(GEOM), *args], check=True, capture_output=True,
                          text=True, env=env).stdout.strip()


def robot_source(path: str, role: str) -> dict:
    p = GEOM / path
    return {"repo": "robot", "commit": ROBOT_COMMIT, "path": path, "sha256": sha256(p),
            "git_blob": git("rev-parse", f"HEAD:{path}"), "bytes": p.stat().st_size, "role": role}


def line_of(path: str, pattern: str) -> int:
    for n, line in enumerate((GEOM / path).read_text(encoding="utf-8").splitlines(), 1):
        if re.search(pattern, line):
            return n
    raise LookupError(f"{pattern!r} not in {path}")


def _module_assigns(path: str):
    """Top-level `NAME = value` and `NAME: T = value` statements of a committed module, with their line and the
    attribute docstring that follows them. Read with ast: the module is never imported or executed."""
    import ast

    src = (GEOM / path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    out = {}
    for i, node in enumerate(tree.body):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name = node.target.id
        else:
            continue
        out[name] = {"node": node.value, "line": node.lineno, "doc": _doc_after(tree.body, i)}
    return out, tree, src


def _doc_after(body: list, i: int) -> str | None:
    import ast

    nxt = body[i + 1] if i + 1 < len(body) else None
    if isinstance(nxt, ast.Expr) and isinstance(nxt.value, ast.Constant) and isinstance(nxt.value.value, str):
        return " ".join(nxt.value.value.split())
    return None


def _dict_entry(node, key: str):
    """The value node stored under `key` in a dict display."""
    import ast

    for k, v in zip(node.keys, node.values):
        if k is not None and ast.literal_eval(k) == key:
            return v
    raise LookupError(key)


def freeze_fastener_geometry() -> dict:
    """M4 screw-head geometry and the four nut-factor constants drawn in fig02, with their committed anchors."""
    import ast

    b_path, m_path, t_path = "cad/lib/build.py", "cad/lib/fastener_mass.py", "tests/test_audit_20261207_cad.py"
    b, b_tree, b_src = _module_assigns(b_path)
    m, _, _ = _module_assigns(m_path)

    def entry(table: dict, path: str, name: str, key: str | None = None) -> dict:
        node = table[name]["node"]
        line = table[name]["line"]
        if key is not None:
            node = _dict_entry(node, key)
            line = node.lineno
        return {"value": ast.literal_eval(node), "anchor": f"{path}:{line}", "doc": table[name]["doc"]}

    # SCREWS['M4'] is a positional Screw(...) call; its field names and field docstrings come from the dataclass body.
    cls = next(n for n in b_tree.body if isinstance(n, ast.ClassDef) and n.name == "Screw")
    fields, field_docs = [], {}
    for i, n in enumerate(cls.body):
        if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            fields.append(n.target.id)
            doc = _doc_after(cls.body, i)
            if doc:
                field_docs[n.target.id] = doc
    call = _dict_entry(b["SCREWS"]["node"], "M4")
    if not (isinstance(call, ast.Call) and getattr(call.func, "id", None) == "Screw" and not call.keywords
            and len(call.args) == len(fields)):
        raise SystemExit("SCREWS['M4'] is not a positional Screw(...) call with every field")
    screw_m4 = dict(zip(fields, (ast.literal_eval(a) for a in call.args)))

    def func(name: str):
        return next(n for n in b_tree.body if isinstance(n, ast.FunctionDef) and n.name == name)

    seat, tdia = func("head_seat"), func("thread_diameter")
    seat_ret = [n for n in ast.walk(seat) if isinstance(n, ast.Return)][-1]
    tdia_ret = [n for n in ast.walk(tdia) if isinstance(n, ast.Return)][-1]

    t_text = (GEOM / t_path).read_text(encoding="utf-8")
    order_line = line_of(t_path, r"NUT_FACTOR_STRIP_SOCKET < b\.NUT_FACTOR_STRIP_COUNTERSUNK < "
                                 r"b\.NUT_FACTOR_CLAMP_SOCKET < b\.NUT_FACTOR_CLAMP_COUNTERSUNK")
    holders = [n for n in ast.walk(ast.parse(t_text)) if isinstance(n, ast.FunctionDef)
               and n.lineno <= order_line <= n.end_lineno]
    test_name = min(holders, key=lambda n: n.end_lineno - n.lineno).name

    names = ("NUT_FACTOR_STRIP_SOCKET", "NUT_FACTOR_CLAMP_SOCKET", "NUT_FACTOR_STRIP_COUNTERSUNK",
             "NUT_FACTOR_CLAMP_COUNTERSUNK")
    record = {
        "schema": "tk-freeze/1",
        "robot_commit": ROBOT_COMMIT,
        "purpose": "M4 screw-head geometry and the four nut-factor constants drawn in fig02",
        "read_with": "python ast on the committed source text; no robot module was imported or executed",
        "nut_factors": {n: entry(b, b_path, n) for n in names},
        "nut_factor_function": f"{b_path}:{line_of(b_path, r'^def nut_factor')}",
        "ordering_assert": {"anchor": f"{t_path}:{order_line}", "test": test_name,
                            "text": t_text.splitlines()[order_line - 1].strip()},
        "screw_M4": {"fields": screw_m4, "anchor": f"{b_path}:{call.lineno}",
                     "table_anchor": f"{b_path}:{b['SCREWS']['line']}", "field_docs": field_docs},
        "iso_10642_head_M4": entry(b, b_path, "ISO_10642_HEAD", "M4"),
        "iso_10642_head_min_M4": entry(b, b_path, "ISO_10642_HEAD_MIN", "M4"),
        "pitch_M4": entry(b, b_path, "PITCH", "M4"),
        "head_seat": {"anchor": f"{b_path}:{seat.lineno}", "returns": ast.get_source_segment(b_src, seat_ret.value),
                      "doc": " ".join((ast.get_docstring(seat) or "").split())},
        "thread_diameter": {"anchor": f"{b_path}:{tdia.lineno}",
                            "returns": ast.get_source_segment(b_src, tdia_ret.value)},
        "socket_head_M4": entry(m, m_path, "SOCKET_HEAD", "M4"),
        "flat_head_M4": entry(m, m_path, "FLAT_HEAD", "M4"),
        "sources": [robot_source(p, r) for p, r in (
            (b_path, "nut-factor constants, SCREWS, ISO 10642 head table, pitch, head_seat (fig02)"),
            (m_path, "ISO 4762 and ISO 10642 head dimensions (fig02)"),
            (t_path, "nut-factor ordering assert (fig02)"),
        )],
    }
    text = json.dumps(record, indent=1, ensure_ascii=False) + "\n"
    if has_workstation_path(text):
        raise SystemExit("frozen fastener geometry holds a workstation path")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "fastener_geometry_744e8cc.json").write_text(text, encoding="utf-8")
    return record


def _check_checkout() -> None:
    head = git("rev-parse", "HEAD")
    if head != ROBOT_COMMIT:
        raise SystemExit(f"robot checkout is at {head}, not {ROBOT_COMMIT}")
    if git("status", "--porcelain"):
        raise SystemExit("robot checkout is not clean")


def main() -> None:
    _check_checkout()
    if sys.argv[1:] == ["fastener-geometry"]:
        rec = freeze_fastener_geometry()
        print(json.dumps({k: v for k, v in rec.items() if k != "sources"}, indent=1, ensure_ascii=False))
        print("froze fastener_geometry_744e8cc.json into", rel(DATA))
        return
    COUNCIL = Path(os.environ["TK_COUNCIL_TSV"]).resolve()
    DATA.mkdir(parents=True, exist_ok=True)
    record = {"schema": "tk-freeze/1", "robot_commit": ROBOT_COMMIT, "files": {}}

    # Verbatim copies of the generator's committed outputs.
    for src, dst, role in (
        ("cad/out/fasteners.csv", "fasteners_744e8cc.csv", "fastener census (fig09)"),
        ("tools/mass_table.csv", "mass_table_744e8cc.csv", "per-row CAD mass, weighed_g column (fig08)"),
    ):
        data = (GEOM / src).read_bytes()
        (DATA / dst).write_bytes(data)
        record["files"][dst] = {"source": robot_source(src, role), "sha256": sha256(DATA / dst)}

    # Council review table: the tk1 cad-spec slice, rounds 1 to 12 (round 13 postdates the paper's pin).
    raw = COUNCIL.read_bytes()
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8")), delimiter="\t"))
    header, body = rows[0], rows[1:]
    keep = [r for r in body if len(r) >= 7 and r[1] == "tk1" and r[2] == "cad-spec" and r[0].isdigit() and int(r[0]) <= 12]
    if len(keep) != 36:
        raise SystemExit(f"expected 36 seat reviews in R1-R12, found {len(keep)}")
    out = io.StringIO()
    w = csv.writer(out, delimiter="\t", lineterminator="\n")
    w.writerow(header)
    w.writerows(keep)
    (DATA / "council_tk1_cad-spec_r01-r12.tsv").write_text(out.getvalue(), encoding="utf-8")
    record["files"]["council_tk1_cad-spec_r01-r12.tsv"] = {
        "source": {"repo": "audit scratch", "path": "2026-12-07-tk-full-audit/council_scores.tsv",
                   "sha256_at_freeze": hashlib.sha256(raw).hexdigest(), "rows_at_freeze": len(body),
                   "filter": "repo == tk1 and slice == cad-spec and round <= 12",
                   "note": "live table, appended after the paper's pin (round 13 at 6771434 excluded)"},
        "sha256": sha256(DATA / "council_tk1_cad-spec_r01-r12.tsv"), "rows": len(keep)}

    # Facts read from committed files (no generator run).
    inert = json.loads((GEOM / "assets/inertials.json").read_text())
    modules = {k: v for k, v in inert.items() if k.startswith("module:") or k in ("left_wheel", "right_wheel")}
    legged = {k: v for k, v in inert.items() if k not in modules}
    # The swappable top module: the torso merged into module:top plus the arm, neck, head and finger links it carries
    # (dossier.md:143 derives 9.690185 kg this way).
    top_links = sorted(k for k in legged if re.search(r"shoulder|upper_arm|forearm|hand|neck|head|finger", k))
    top_kg = inert["module:top"]["mass"] + sum(legged[k]["mass"] for k in top_links)
    xml = (GEOM / "assets/tk1.xml").read_text()
    policy = json.loads((GEOM / "assets/policies/walk.trained_model.json").read_text())
    with open(GEOM / "tools/mass_table.csv", newline="") as fh:
        mt = list(csv.DictReader(fh))
    mt_total_g = sum(float(r["qty"]) * float(r["cad_g_each"]) for r in mt)
    sys.path.insert(0, str(GEOM))
    from spec import robot as R  # light: dataclasses and numbers only

    facts = {
        "inertials": {
            "entries": len(inert), "sources": sorted({v.get("source") for v in inert.values()}),
            "legged_links": len(legged), "legged_mass_kg": sum(v["mass"] for v in legged.values()),
            "module_entries": {k: v["mass"] for k, v in modules.items()},
            "all_entries_mass_kg": sum(v["mass"] for v in inert.values()),
            "bytes": (GEOM / "assets/inertials.json").stat().st_size,
            "modules_kg": {
                "top": top_kg,
                "legs": sum(v["mass"] for v in legged.values()) - top_kg,
                "wheels": inert["module:wheels"]["mass"] + inert["left_wheel"]["mass"] + inert["right_wheel"]["mass"],
                "stand": inert["module:stand"]["mass"],
            },
            "top_module_rule": "module:top + " + " + ".join(top_links),
        },
        "mjcf": {
            "bytes": (GEOM / "assets/tk1.xml").stat().st_size,
            "option": re.search(r"<option [^>]*/>", xml).group(0),
            "bodies": xml.count("<body"),
            "shoulder_pitch_range_count": xml.count('range="-2.5 1"'),
        },
        "policy_walk": {
            "total_mass_kg": policy.get("total_mass_kg"),
            "training_timestep": policy.get("training_options", {}).get("timestep"),
            "evaluation_timestep": policy.get("evaluation_options", {}).get("timestep"),
            "keys": sorted(policy.keys()),
        },
        "mass_table": {"rows": len(mt), "total_kg": mt_total_g / 1000.0,
                       "weighed_g_filled": sum(1 for r in mt if r["weighed_g"].strip())},
        "mass_budget": {
            "caps_kg": {c.group: c.cap_kg for c in R.MASS_BUDGET},
            "target_kg": R.TARGET_MASS_KG,
            "structure_reserve_kg": dict(R.STRUCTURE_RESERVE_KG),
            "anchor": f"spec/robot.py:{line_of('spec/robot.py', r'^MASS_BUDGET')}",
        },
        "anchors": {
            name: f"cad/lib/build.py:{line_of('cad/lib/build.py', '^' + name + ' = ')}"
            for name in ("ISO_2768_M_TOL", "RS_M4_OUTPUT_TORQUE", "A01_OUTPUT_TORQUE", "RS00_OUTPUT_TORQUE",
                         "M3_HOUSING_TORQUE", "M4_HOUSING_TORQUE", "RS00_HOUSING_TORQUE", "NUT_FACTOR_STRIP_SOCKET",
                         "NUT_FACTOR_CLAMP_SOCKET", "NUT_FACTOR_STRIP_COUNTERSUNK", "NUT_FACTOR_CLAMP_COUNTERSUNK",
                         "AL_THREAD_SHEAR_MPA", "EL05_OUTPUT_TORQUE")
        },
    }
    facts["anchors"]["nut_factor"] = f"cad/lib/build.py:{line_of('cad/lib/build.py', r'^def nut_factor')}"
    facts["anchors"]["_physics"] = f"sim/model.py:{line_of('sim/model.py', r'def _physics')}"
    facts["anchors"]["trained_model_drift"] = f"sim/model.py:{line_of('sim/model.py', r'def trained_model_drift')}"
    facts["anchors"]["mass_rollup"] = f"cad/export.py:{line_of('cad/export.py', r'^def mass_rollup')}"
    facts["anchors"]["merged_bodies"] = f"cad/export.py:{line_of('cad/export.py', r'def merged_bodies')}"
    facts["anchors"]["build_mjcf"] = next(
        f"{p}:{line_of(p, r'def build_mjcf')}" for p in ("sim/model.py", "sim/mjcf.py", "cad/export.py", "sim/build.py")
        if (GEOM / p).exists() and re.search(r"def build_mjcf", (GEOM / p).read_text()))
    record["facts"] = facts
    record["sources"] = [robot_source(p, r) for p, r in (
        ("assets/inertials.json", "link inertials (fig06, fig08)"),
        ("assets/tk1.xml", "generated MJCF (fig06)"),
        ("assets/policies/walk.trained_model.json", "policy physics stamp (fig06)"),
        ("spec/robot.py", "mass budget caps (fig08)"),
        ("cad/lib/build.py", "torque classes and nut factors (fig02-fig05)"),
        ("sim/model.py", "parity gate B (fig06)"),
        ("cad/export.py", "mass roll-up and inertia merge (fig06, fig08)"),
    )]
    (DATA / "robot_facts_744e8cc.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    text = (DATA / "robot_facts_744e8cc.json").read_text()
    if has_workstation_path(text):
        raise SystemExit("frozen facts hold a workstation path")
    freeze_fastener_geometry()
    print(json.dumps(facts, indent=1, ensure_ascii=False))
    print("froze", ", ".join(sorted(record["files"]) + ["fastener_geometry_744e8cc.json"]), "into", rel(DATA))


if __name__ == "__main__":
    main()

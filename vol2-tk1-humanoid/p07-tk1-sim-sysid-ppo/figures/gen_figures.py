"""Regenerate the Paper 07 figures and write figures/figure_manifest.json.

Each figure script runs in its own process, in manuscript order, sharing one read-only export of the anchor commit
(P07_ANCHOR_TREE). The driver then records every figure the sections include: its PDF and 600 dpi PNG (width, height,
SHA-256, bytes, page or pixel size), the script that draws it, and the raw_materials files the script reads and
writes. A script that writes any file other than the ones listed for it stops the run. The manifest holds no absolute
path and no timestamp, so two runs in one environment give identical bytes.

Options:
  --dump           first rerun dump_walk_eval_t1.py, the anchor walk evaluation the walk figures read (slow)
  --manifest-only  run no script; rewrite the manifest from the files on disk

Run from the paper directory with:
  PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  <venv python> -B figures/gen_figures.py
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import importlib.metadata  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

MANIFEST = C.FIGURES / "figure_manifest.json"
PAPER_ID = "tk2026p07"
# (stem, files the script writes besides its PDF and PNG, files it reads), in manuscript order
FIGURES = (
    ("fig_tk1_mujoco_multiview_render",
     ("raw_materials/mujoco_render_geometry.json", "figures/fig_tk1_mujoco_multiview_render.plate.json"), ()),
    ("fig_sim_to_policy_pipeline_overview", ("raw_materials/pipeline_sources.json",),
     ("raw_materials/walk_eval_T1.json",)),
    ("fig_actuator_thermal_divergence_model", ("raw_materials/actuator_divergence_traces.json",), ()),
    ("fig_thermal_overload_law_curves", ("raw_materials/thermal_overload_law_curves.json",), ()),
    ("fig_symmetry_involution_operator", ("raw_materials/symmetry_involution_map.json",), ()),
    ("fig_sysid_training_envelope_gate", ("raw_materials/sysid_synthetic_rig.json",), ()),
    ("fig_walk_eval_torque_gate_margins", ("raw_materials/walk_eval_torque_gate_margins.json",),
     ("raw_materials/walk_eval_T1.json", "raw_materials/torque_check_T1.json")),
    ("fig_walk_eval_endurance_allowance", ("raw_materials/walk_eval_endurance_allowance.json",),
     ("raw_materials/walk_eval_T1.json",)),
)
DUMP = ("dump_walk_eval_t1", ("raw_materials/walk_eval_T1.json", "raw_materials/torque_check_T1.json"))
SHARED = ("figures/_common.py", "figures/_diagram.py", "figures/gen_figures.py", "figures/audit_figures.py",
          "figures/dump_walk_eval_t1.py")
WIDTH = {"figure*": C.WIDE, "figure": C.TEXT}
TEX_WIDTH = {"figure*": "width=\\textwidth", "figure": "width=\\linewidth"}
TOOLS = ("numpy", "scipy", "matplotlib", "pillow", "mujoco")
ENV = {"PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
       "VECLIB_MAXIMUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1", "MPLBACKEND": "Agg"}
COMMAND = ("PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
           "NUMEXPR_NUM_THREADS=1 <venv python> -B figures/gen_figures.py")
QUIET = ("Apple Chancery",)  # font-manager notices about a macOS system font that no figure uses

INCLUDE = re.compile(r"\\includegraphics\[([^\]]*)\]\{figures/([A-Za-z0-9_]+)\.pdf\}")
BEGIN = re.compile(r"\\begin\{(figure\*?)\}")
END = re.compile(r"\\end\{figure\*?\}")
LABEL = re.compile(r"\\label\{([^}]+)\}")
COMMENT = re.compile(r"(?<!\\)%.*")
MEDIABOX = re.compile(rb"/MediaBox\s*\[\s*([-+\d.]+)\s+([-+\d.]+)\s+([-+\d.]+)\s+([-+\d.]+)\s*\]")


def references() -> dict[str, dict]:
    """Every \\includegraphics of figures/<stem>.pdf in sections/*.tex: place, float, options and label."""
    refs = {}
    for tex in sorted((C.PAPER / "sections").glob("*.tex")):
        lines = [COMMENT.sub("", ln) for ln in tex.read_text(encoding="utf-8").splitlines()]
        env = None
        for n, line in enumerate(lines, 1):
            m = BEGIN.search(line)
            if m:
                env = m.group(1)
            for inc in INCLUDE.finditer(line):
                stem = inc.group(2)
                if env is None:
                    raise SystemExit(f"sections/{tex.name}:{n}: {stem} is included outside a figure float")
                if stem in refs:
                    raise SystemExit(f"sections/{tex.name}:{n}: {stem} is included twice")
                label = None
                for k in range(n - 1, len(lines)):
                    lab = LABEL.search(lines[k])
                    if lab:
                        label = lab.group(1)
                        break
                    if END.search(lines[k]):
                        break
                refs[stem] = {"tex": f"sections/{tex.name}:{n}", "float": env, "options": inc.group(1),
                              "label": label}
            if END.search(line):
                env = None
    return refs


def check_references(refs: dict) -> None:
    stems = [f[0] for f in FIGURES]
    missing, extra = sorted(set(stems) - set(refs)), sorted(set(refs) - set(stems))
    if missing or extra:
        raise SystemExit(f"sections include {sorted(refs)}; the driver draws {stems} (missing {missing}, extra {extra})")
    for stem in stems:
        ref = refs[stem]
        if ref["options"] != TEX_WIDTH[ref["float"]]:
            raise SystemExit(f"{ref['tex']}: {stem} in {ref['float']} is set at [{ref['options']}]")
        if ref["label"] != f"fig:{stem}":
            raise SystemExit(f"{ref['tex']}: {stem} carries label {ref['label']}")


def stamps() -> dict[str, int]:
    out = {}
    for base in (C.FIGURES, C.RAW):
        for p in sorted(base.iterdir()):
            if p.is_file():
                out[C.paper_rel(p)] = p.stat().st_mtime_ns
    return out


def design_snapshot() -> dict[str, str]:
    return {p.relative_to(C.DESIGN).as_posix(): C.sha256(p) for p in sorted(C.DESIGN.rglob("*")) if p.is_file()}


def run(name: str, writes) -> None:
    """Run figures/<name>.py in a fresh process and prove it wrote exactly its listed files."""
    before = stamps()
    env = dict(os.environ, **ENV, P07_ANCHOR_TREE=str(C.anchor_tree()))
    proc = subprocess.run([sys.executable, "-B", str(C.FIGURES / f"{name}.py")], cwd=C.PAPER, env=env,
                          capture_output=True, text=True)
    shown = [ln for ln in (proc.stdout + proc.stderr).splitlines() if not any(q in ln for q in QUIET)]
    for ln in shown:
        print(f"  {ln}")
    if proc.returncode:
        raise SystemExit(f"figures/{name}.py exited with status {proc.returncode}")
    warned = [ln for ln in shown if "warning" in ln.lower()]
    if warned:
        raise SystemExit(f"figures/{name}.py reported a warning: {warned[0]}")
    expected = set(writes)
    if name.startswith("fig_"):
        expected |= {f"figures/{name}.pdf", f"figures/{name}.png"}
    touched = sorted(k for k, v in stamps().items() if before.get(k) != v)
    if touched != sorted(expected):
        raise SystemExit(f"figures/{name}.py wrote {touched}, expected {sorted(expected)}")


def file_record(rel: str) -> dict:
    path = C.PAPER / rel
    return {"file": rel, "sha256": C.sha256(path), "bytes": path.stat().st_size}


def pdf_record(rel: str, width: float) -> dict:
    rec = file_record(rel)
    boxes = MEDIABOX.findall((C.PAPER / rel).read_bytes())
    if len(boxes) != 1:
        raise SystemExit(f"{rel}: {len(boxes)} page boxes, expected one page")
    x0, y0, x1, y1 = (float(v) for v in boxes[0])
    if abs((x1 - x0) - 72.0 * width) > 1e-6:
        raise SystemExit(f"{rel}: page {x1 - x0} pt wide, expected {72.0 * width}")
    rec["page_pt"] = [x1 - x0, y1 - y0]
    return rec


def png_record(rel: str, width: float) -> dict:
    from PIL import Image

    rec = file_record(rel)
    with Image.open(C.PAPER / rel) as im:
        size, mode, dpi = im.size, im.mode, im.info.get("dpi")
    if mode != "RGB":
        raise SystemExit(f"{rel}: mode {mode}, expected RGB")
    if size[0] != round(width * C.DPI):
        raise SystemExit(f"{rel}: {size[0]} px wide, expected {round(width * C.DPI)}")
    if dpi is None or any(abs(float(v) - C.DPI) > 0.01 for v in dpi):
        raise SystemExit(f"{rel}: resolution {dpi}, expected {C.DPI} dpi")
    rec.update(px=list(size), dpi=C.DPI, mode=mode)
    return rec


def manifest(refs: dict) -> dict:
    tk = C.tk()
    style = C.DESIGN / "tk_plot_style.py"

    def rel(path: Path) -> str:
        return Path(os.path.relpath(path, C.PAPER)).as_posix()

    figures = []
    for stem, writes, reads in FIGURES:
        ref = refs[stem]
        width = WIDTH[ref["float"]]
        pdf = pdf_record(f"figures/{stem}.pdf", width)
        png = png_record(f"figures/{stem}.png", width)
        if abs(pdf["page_pt"][1] / 72.0 - png["px"][1] / C.DPI) > 1.0 / C.DPI:
            raise SystemExit(f"{stem}: the PDF page and the PNG differ in height")
        figures.append({"stem": stem, "tex": ref["tex"], "float": ref["float"], "tex_options": ref["options"],
                        "label": ref["label"], "width_in": width, "height_in": png["px"][1] / C.DPI,
                        "pdf": pdf, "png": png, "script": file_record(f"figures/{stem}.py"),
                        "writes": [file_record(r) for r in writes], "reads": [file_record(r) for r in reads]})
    return {
        "paper": PAPER_ID,
        "anchor": {"commit": C.ANCHOR, "pinned_sha256": dict(C.PINNED)},
        "house_style": {"module": rel(style), "sha256": C.sha256(style), "creator": tk.CREATOR,
                        "rubric": rel(C.RUBRIC), "rubric_sha256": C.sha256(C.RUBRIC)},
        "environment": {"python": platform.python_version(),
                        **{t: importlib.metadata.version(t) for t in TOOLS}},
        "command": COMMAND,
        "rules": {"dpi": C.DPI, "width_in": WIDTH, "png_mode": "RGB",
                  "provenance": "simulation, analytical model, code or digital render of the anchor; no hardware"},
        "shared": [file_record(r) for r in SHARED],
        "inputs": [dict(file_record(r), written_by=f"figures/{DUMP[0]}.py") for r in DUMP[1]],
        "figures": figures,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Regenerate the Paper 07 figures and their manifest.")
    ap.add_argument("--dump", action="store_true", help="first rerun the anchor walk evaluation (slow)")
    ap.add_argument("--manifest-only", action="store_true", help="run no script; rewrite the manifest only")
    args = ap.parse_args()
    if args.dump and args.manifest_only:
        ap.error("--dump and --manifest-only exclude each other")
    design = design_snapshot()
    refs = references()
    check_references(refs)
    if not args.manifest_only:
        C.anchor_tree()
        jobs = ([DUMP] if args.dump else []) + [(stem, writes) for stem, writes, _ in FIGURES]
        for name, writes in jobs:
            print(f"figures/{name}.py")
            run(name, writes)
    C.write_json(MANIFEST, manifest(refs))
    print(C.paper_rel(MANIFEST))
    if (C.FIGURES / "__pycache__").exists():
        raise SystemExit("figures/__pycache__ appeared")
    if design_snapshot() != design:
        raise SystemExit("the design system changed during the run")
    return 0


if __name__ == "__main__":
    sys.exit(main())

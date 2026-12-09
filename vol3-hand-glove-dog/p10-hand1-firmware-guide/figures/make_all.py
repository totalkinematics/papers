"""Render the complete P10 figure suite (fig01 to fig08) from the evidence cached in data/.

Each make_figNN_*.py script builds one figure with the house style
(papers/_design_system/tk_plot_style.py), audits it (TkStyleWarning, text below 7 pt,
text inks that fail WCAG 2.1, text outside the canvas, overlapping text, text on markers)
and writes figNN_*.pdf (vector, TrueType Inter) and figNN_*.png (300 dpi, RGB, white).

This driver runs the scripts one at a time, each in a fresh interpreter with
single-threaded BLAS and the Agg backend. It prints each script's summary line, checks
that both outputs were rewritten and are non-empty, and exits non-zero if any script fails.

Usage:  python make_all.py [fig01 fig04 ...]     (no arguments: all eight figures)

The cached evidence in data/ is regenerated, read-only against the pinned hand1 commits,
by `python extract_data.py all`; this driver never re-extracts.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

FIG_DIR = Path(__file__).resolve().parent
ENV = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "MPLBACKEND": "Agg",
    "PYTHONDONTWRITEBYTECODE": "1",
}


def scripts(selected):
    found = sorted(FIG_DIR.glob("make_fig[0-9][0-9]_*.py"))
    if not selected:
        return found
    picked = [s for s in found if any(s.stem[len("make_"):].startswith(k) for k in selected)]
    unknown = [k for k in selected if not any(s.stem[len("make_"):].startswith(k) for s in found)]
    if unknown:
        sys.exit("no figure script matches: %s" % ", ".join(unknown))
    return picked


def run(script):
    """Run one figure script; return a list of failure strings (empty on success)."""
    stem = script.stem[len("make_"):]
    env = dict(os.environ, **ENV)
    t0 = time.time()
    proc = subprocess.run([sys.executable, str(script)], cwd=FIG_DIR, env=env,
                          capture_output=True, text=True)
    dt = time.time() - t0
    lines = (proc.stdout + proc.stderr).strip().splitlines()
    summary = next((ln for ln in reversed(lines) if ln.startswith("size ")), "no summary line")
    print("%-28s %5.1f s  %s" % (stem, dt, summary))
    fails = []
    if proc.returncode != 0:
        fails.append("%s exited %d" % (script.name, proc.returncode))
        for ln in lines[-30:]:
            print("    " + ln)
    for ext in (".pdf", ".png"):
        out = FIG_DIR / (stem + ext)
        if not out.is_file() or out.stat().st_size == 0:
            fails.append("%s missing or empty" % out.name)
        elif out.stat().st_mtime < t0 - 1.0:
            fails.append("%s was not rewritten" % out.name)
    return fails


def main(argv):
    todo = scripts(argv)
    failures = []
    for script in todo:
        failures += run(script)
    print("%d figure(s), %d failure(s)" % (len(todo), len(failures)))
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

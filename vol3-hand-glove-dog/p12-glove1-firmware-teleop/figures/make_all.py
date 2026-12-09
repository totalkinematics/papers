"""Re-render every P12 figure: run `python make_all.py` from any directory.

Each fig_*.py script is self-contained and writes <stem>.pdf and <stem>.png
next to itself. This runner executes them in turn with single-threaded BLAS
and the Agg backend, and stops at the first script that fails an assert,
raises a warning, or reports a layout QA note (clipping, overlap, spill, or
text touched by a line).
"""

import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
           VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", MPLBACKEND="Agg",
           PYTHONDONTWRITEBYTECODE="1")


def main():
    scripts = sorted(glob.glob(os.path.join(HERE, "fig_*.py")))
    for path in scripts:
        name = os.path.basename(path)
        run = subprocess.run([sys.executable, path], cwd=HERE, env=ENV,
                             capture_output=True, text=True)
        out = (run.stdout + run.stderr).strip()
        print(out if out else name, flush=True)
        if run.returncode or ", 0 QA notes, 0 warnings" not in run.stdout:
            sys.exit("failed: " + name)
    print("rendered %d figures, 0 QA notes, 0 warnings" % len(scripts))


if __name__ == "__main__":
    main()

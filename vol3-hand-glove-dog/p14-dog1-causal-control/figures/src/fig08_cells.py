"""Record the per-cell results of the committed 120-cell co-simulation matrix (Figure 8).

The committed Node.js suite app/test/main_guards.test.mjs runs the unmodified
app/src/main.js against SimSupervisor, a JavaScript model of the Teensy
supervisor, over a 120-cell warm-start Arm -> Disarm -> re-Arm matrix (lines
3071-3099 at the pinned commit). The test asserts four properties per cell but
logs nothing, so this script

1. checks that the export holds the pinned blob of the test file;
2. runs the committed file unmodified (`node --test`) and requires every test
   in it to pass;
3. copies app/ to a temporary folder and adds a recording line after each
   cell's runScenario() call (the scenario and all asserts are untouched), runs
   that copy, and requires the same pass result;
4. writes figures/data/fig08_cells.csv (one row per cell, the four assertion
   outcomes and the fields they are computed from) and fig08_cells.json.

Nothing in the export is modified.

Usage:  python figures/src/fig08_cells.py <clean git archive of the pinned commit> [--node node]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
TEST = "app/test/main_guards.test.mjs"
TEST_BLOB = "2063485dd48d955074a3c3954259ac5bbca597c0"  # git rev-parse PIN:app/test/main_guards.test.mjs
OUT = Path(__file__).resolve().parents[1] / "data"

CELL_CALL = """            const r = runScenario({
              U,
              D,
              warmup: true,
              disarmAt,
              rearmAt: disarmAt + rearmOff,
              rearmOnceUnlocked: true,
              totalMs,
            });
"""
RECORD = """            globalThis.__fig08.push({ U, D, disarmAt, rearmOff, totalMs,
              uncommandedDrops: r.uncommandedDrops.length,
              uncommandedFalseIntoArmed: r.uncommandedFalseIntoArmed.length,
              rearmOnUnlockDone: r.rearmOnUnlockDone, finalRobotMode: r.finalRobotMode,
              rearmAtBtnDisabled: r.rearmAtBtnDisabled, lastArmClickAt: r.lastArmClickAt });
"""
END_OF_MATRIX = '    assert.equal(cellsRun, 120, "G8 must execute all 120 Arm->Disarm->re-Arm cells");\n'
DUMP = '    __fig08_write(process.env.FIG08_OUT, JSON.stringify(globalThis.__fig08));\n'
HEADER = 'import { writeFileSync as __fig08_write } from "node:fs";\nglobalThis.__fig08 = [];\n'


def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def run_node(node, cwd, env=None):
    p = subprocess.run([node, "--test", "test/main_guards.test.mjs"], cwd=cwd, env=env,
                       capture_output=True, text=True)
    tally = dict(re.findall(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$", p.stdout, re.M))
    tally = {k: int(v) for k, v in tally.items()}
    if p.returncode != 0 or tally.get("fail", 1) != 0 or tally.get("pass", 0) != tally.get("tests", -1):
        sys.stderr.write(p.stdout[-4000:] + p.stderr[-4000:])
        raise SystemExit("node --test failed in %s" % cwd)
    return tally


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, help="clean git archive of the pinned commit")
    ap.add_argument("--node", default="node")
    a = ap.parse_args(argv)
    node = shutil.which(a.node) or a.node
    src = (a.export / TEST).read_bytes()
    if git_blob(src) != TEST_BLOB:
        raise SystemExit("%s in the export is not the pinned blob" % TEST)
    text = src.decode("utf-8")
    lines = text.splitlines()
    span = "\n".join(lines[3070:3099])
    for needle in ("for (const U of [10, 300])", "for (const D of [300, 500, 700, 1000, 3000])",
                   "for (const disarmAt of [350, 400, 600])", "for (const rearmOff of [50, 100, 200, 400])",
                   'assert.equal(cellsRun, 120'):
        if needle not in span:
            raise SystemExit("lines 3071-3099 no longer hold the matrix (%s)" % needle)
    if text.count(CELL_CALL) != 1 or text.count(END_OF_MATRIX) != 1:
        raise SystemExit("instrumentation anchors not found exactly once")
    version = subprocess.run([node, "--version"], capture_output=True, text=True, check=True).stdout.strip()

    committed = run_node(node, a.export / "app")

    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        shutil.copytree(a.export / "app", app)
        inst = HEADER + text.replace(CELL_CALL, CELL_CALL + RECORD).replace(END_OF_MATRIX, END_OF_MATRIX + DUMP)
        (app / "test" / "main_guards.test.mjs").write_text(inst, encoding="utf-8")
        out_json = Path(tmp) / "cells.json"
        env = dict(os.environ, FIG08_OUT=str(out_json))
        instrumented = run_node(node, app, env)
        cells = json.loads(out_json.read_text(encoding="utf-8"))
    if instrumented != committed:
        raise SystemExit("instrumented copy changed the test tally: %s vs %s" % (instrumented, committed))
    if len(cells) != 120:
        raise SystemExit("expected 120 cells, recorded %d" % len(cells))

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in cells:
        a1 = c["uncommandedDrops"] == 0
        a2 = c["uncommandedFalseIntoArmed"] == 0
        a3 = bool(c["rearmOnUnlockDone"])
        a4 = c["finalRobotMode"] in ("active", "holding")
        rows.append({
            "U_ms": c["U"], "D_ms": c["D"], "disarm_ms": c["disarmAt"], "rearm_offset_ms": c["rearmOff"],
            "total_ms": c["totalMs"],
            "a1_no_uncommanded_limp_drop": a1, "a2_no_uncommanded_enable_false_into_armed": a2,
            "a3_arm_unlocks_after_causal_idle": a3, "a4_finishes_standing": a4,
            "all_four_pass": a1 and a2 and a3 and a4,
            "uncommanded_drops": c["uncommandedDrops"],
            "uncommanded_enable_false_into_armed": c["uncommandedFalseIntoArmed"],
            "final_robot_mode": c["finalRobotMode"],
            "arm_locked_at_scheduled_rearm": c["rearmAtBtnDisabled"],
            "last_arm_click_ms": c["lastArmClickAt"],
        })
    csv_path = OUT / "fig08_cells.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("yes" if v is True else "no" if v is False else v) for k, v in r.items()})
    meta = {
        "pin": PIN,
        "test_file": TEST,
        "test_blob": TEST_BLOB,
        "matrix_lines": "3071-3099",
        "node": version,
        "committed_file_tally": committed,
        "instrumented_copy_tally": instrumented,
        "instrumentation": "one recording statement after each cell's runScenario() call and one dump "
                           "after the 120-cell count assert; scenario and asserts unchanged",
        "cells": len(rows),
        "cells_all_four_pass": sum(r["all_four_pass"] for r in rows),
        "csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
    }
    (OUT / "fig08_cells.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("cells %d, all four pass in %d; committed file %s" % (len(rows), meta["cells_all_four_pass"], committed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

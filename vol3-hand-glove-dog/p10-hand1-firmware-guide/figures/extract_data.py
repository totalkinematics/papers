"""Extract every number the P10 figures plot, read-only, from the pinned hand1 commits.

All repository content is read with `git show` / `git archive` into a throwaway temporary
directory, so the hand1 repository and its worktrees are never written. Results are cached
as small JSON/CSV files under figures/data/ and carry SHAs and repo-relative paths only.

Usage:  python extract_data.py [all|fw|replay|guide|measure|steps|ink|council] ...
"""

from __future__ import annotations

import ast
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import types
from collections import Counter, defaultdict
from pathlib import Path

FIG = Path(__file__).resolve().parent
DATA = FIG / "data"
PROJECTS = Path(__file__).resolve().parents[4]
TKHAND = PROJECTS / "tkhand"
AUDIT = Path(os.environ["TK_AUDIT_DIR"]) if os.environ.get("TK_AUDIT_DIR") else (PROJECTS.parent / "scratch" / "tk-audit")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

FW_SHA, FW_SHA_R32, FW_SHA_R33 = "dc9dab3", "336cc74", "ab2f52f"
GUIDE_R14, GUIDE_R15 = "764b939", "031f657"
QUIET = {"PYTHONDONTWRITEBYTECODE": "1"}


# --- git helpers (read-only) ----------------------------------------------------------
GIT_ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0")


def git(*args: str, text: bool = True):
    out = subprocess.run(["git", "-C", str(TKHAND), *args], check=True, capture_output=True, text=text,
                         env=GIT_ENV)
    return out.stdout


def show(sha: str, path: str) -> bytes:
    return git("show", f"{sha}:{path}", text=False)


def archive(sha: str, paths: list[str], dest: Path) -> None:
    """Unpack `paths` at `sha` into dest (a temporary directory), never touching the repo."""
    blob = git("archive", "--format=tar", sha, "--", *paths, text=False)
    with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
        tar.extractall(dest, filter="data")


def same_tree(a: str, b: str, path: str) -> bool:
    return subprocess.run(["git", "-C", str(TKHAND), "diff", "--quiet", a, b, "--", path],
                          env=GIT_ENV).returncode == 0


# Rubric G3: no absolute or home-relative path in any cached JSON.
PATH_LEAK = re.compile(r"""(^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/|~/|[A-Za-z]:[\\/])""",
                       re.M)


def dump(name: str, obj) -> None:
    DATA.mkdir(exist_ok=True)
    text = json.dumps(obj, indent=1, ensure_ascii=False)
    assert not PATH_LEAK.search(text), f"path leak in {name}"
    assert not _seat_leaks(text), f"seat identity leak in {name}"
    (DATA / name).write_text(text + "\n")
    print(f"wrote data/{name}")


# --- fig01: firmware inventory and build membership ----------------------------------
def fw_inventory() -> None:
    files = [p for p in git("ls-tree", "-r", "--name-only", FW_SHA, "--", "firmware/").split() if p]
    lines = {p: show(FW_SHA, p).count(b"\n") for p in files}
    includes = {p: re.findall(r'#include\s+"([^"]+)"', show(FW_SHA, p).decode()) for p in files}
    host = ["tests/firmware_host_test.cpp", "tests/firmware_replay.cpp", "tests/test_firmware.py",
            "tests/test_app.py", "app/sim.py", "app/client.py"]
    host_lines = {p: show(FW_SHA, p).count(b"\n") for p in host}
    frozen = {sha: same_tree(FW_SHA, sha, "firmware/") for sha in (FW_SHA_R32, FW_SHA_R33)}

    # Transitive include closure from each build's translation units (build commands:
    # tests/test_firmware.py:284-312 host unit test, tests/test_app.py:135-147 replay,
    # tests/test_firmware.py:315-333 arduino-cli sketch build, which compiles src/ recursively).
    def resolve(frm: str, inc: str) -> str:
        return os.path.normpath(os.path.join(os.path.dirname(frm), inc))

    def closure(units: list[str]) -> set[str]:
        seen, todo = set(), list(units)
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            src = includes.get(f)
            if src is None:
                src = re.findall(r'#include\s+"([^"]+)"', show(FW_SHA, f).decode())
            for inc in src:
                todo.append(resolve(f, inc) if not inc.startswith("src/") else os.path.normpath("firmware/" + inc))
        return {f for f in seen if f.startswith("firmware/")}

    uf2 = closure(["firmware/firmware.ino", "firmware/src/controller.cpp", "firmware/src/kinematics.cpp",
                   "firmware/src/pca9685.cpp"])
    unit = closure(["firmware/src/controller.cpp", "firmware/src/kinematics.cpp", "tests/firmware_host_test.cpp"])
    replay = closure(["firmware/src/controller.cpp", "firmware/src/kinematics.cpp", "tests/firmware_replay.cpp"])
    audit_src = show(FW_SHA, "tests/test_audit_20261207_fw_app.py").decode()
    audit_inc = sorted(set(re.findall(r'#include \\?"(src/[^"\\]+)\\?"', audit_src)))
    audit_cpp = sorted(set(re.findall(r'FW / "src" / "([a-z0-9_]+\.cpp)"', audit_src)))
    audit = closure([os.path.normpath("firmware/" + i) for i in audit_inc] +
                    [f"firmware/src/{c}" for c in audit_cpp])
    targets = {"uf2": sorted(uf2), "unit": sorted(unit), "replay": sorted(replay), "audit": sorted(audit)}
    # UF2 build sizes are not reproducible here (no arduino-cli); read them from the R32 seat-A gate table (G2).
    g2 = next(ln for ln in _report(32, "firmware-app", "A").read_text().splitlines() if ln.strip().startswith("| G2 |"))
    m = re.search(r"rc=0, (\d+) warnings; sketch (\d+) B .*globals (\d+) B .*UF2 (\d+) B", g2)
    warn, flash, sram, uf2_b = (int(v) for v in m.groups())
    dump("fw_inventory.json", {
        "sha": FW_SHA, "firmware_identical_at": frozen, "lines": lines, "total_lines": sum(lines.values()),
        "includes": includes, "host_lines": host_lines, "targets": targets,
        "audit_harness_includes": audit_inc, "audit_harness_compiled": audit_cpp,
        "uf2_sizes_council": {"flash_B": flash, "sram_B": sram, "uf2_B": uf2_b, "warnings": warn,
                               "source": "firmware-app R32 seat-A council report, gate table row G2 "
                                         "(arduino-cli compile --fqbn rp2040:rp2040:rpipico --warnings all)"},
    })


# --- fig04: bit-exact replay, seeds 0-7 at R32 ----------------------------------------
# Replies produced before any verb is dispatched: LineReader framing (tests/firmware_replay.cpp:73-79) and the
# dispatcher's generic refusals (firmware/src/controller.cpp:227, :231, :235, :415). Everything else is attributed
# to the command's verb.
FRAMING_REPLIES = {"ERR line too long", "ERR bad byte in line", "ERR too many fields", "ERR empty command",
                   "ERR unknown command", "ERR unknown command or wrong arguments"}

def _fn_source(tree: ast.Module, src: str, name: str) -> str:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise KeyError(name)


def replay() -> None:
    sha = FW_SHA_R32
    tmp = Path(tempfile.mkdtemp(prefix="p10_replay_"))
    saved: dict = {}
    try:
        # app/ and cad/ are namespace packages (no __init__.py); app/sim.py imports only cad.parameters.
        archive(sha, ["firmware", "tests/firmware_replay.cpp", "tests/test_app.py", "app/sim.py",
                      "cad/parameters.py"], tmp)
        exe = tmp / "replay_asan"
        flags = ["-std=c++17", "-ffp-contract=off", "-Wall", "-Wextra", "-Werror", "-O1",
                 "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
        cmd = ["clang++", *flags, "-I", str(tmp / "firmware"), str(tmp / "firmware/src/controller.cpp"),
               str(tmp / "firmware/src/kinematics.cpp"), str(tmp / "tests/firmware_replay.cpp"), "-o", str(exe)]
        build = subprocess.run(cmd, capture_output=True, text=True)
        assert build.returncode == 0 and not build.stderr.strip(), build.stderr
        cxx = subprocess.run(["clang++", "--version"], capture_output=True, text=True).stdout.splitlines()[0]

        # The robot venv has its own `cad` package installed, so bind `cad` and `app` explicitly to the R32
        # tree in tmp (both are namespace packages there) instead of relying on sys.path order.
        saved.update({k: sys.modules.pop(k) for k in list(sys.modules) if k.split(".")[0] in ("cad", "app")})
        for pkg in ("cad", "app"):
            mod = types.ModuleType(pkg)
            mod.__path__ = [str(tmp / pkg)]
            sys.modules[pkg] = mod
        from cad import parameters as P  # noqa: E402  (the R32 tree in tmp)
        from app.sim import SimulatedHand  # noqa: E402
        import numpy as np  # noqa: E402
        assert Path(P.__file__).resolve().is_relative_to(tmp.resolve())
        assert Path(sys.modules["app.sim"].__file__).resolve().is_relative_to(tmp.resolve())

        src = (tmp / "tests/test_app.py").read_text()
        tree = ast.parse(src)
        captured: list = []

        class _Sub:  # records the replay's stderr so sanitizer output can be checked
            PIPE = subprocess.PIPE

            @staticmethod
            def run(*a, **k):
                r = subprocess.run(*a, **k)
                captured.append(r)
                return r

        ns = {"np": np, "P": P, "N": len(P.JOINTS), "SimulatedHand": SimulatedHand, "Path": Path,
              "subprocess": _Sub, "__builtins__": __builtins__}
        exec("from __future__ import annotations\n" + "\n\n".join(
            _fn_source(tree, src, f) for f in ("_script", "_same", "_replayed", "_simulated")), ns)

        # Block sizes come straight from the list literals inside _script.
        body = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_script").body
        lits = {}
        for node in body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("fixed", "rail"):
                lits[node.targets[0].id] = eval(compile(ast.Expression(node.value), "_script", "eval"), ns)
        n_fixed, n_rail = len(lits["fixed"]), len(lits["rail"])

        rows, seeds = [], {}
        for seed in range(8):
            script = ns["_script"](seed)
            fw = ns["_replayed"](exe, script)
            err = captured[-1].stderr
            py = ns["_simulated"](script)
            # Walk the script exactly like _simulated, remembering which item made each line.
            sim = SimulatedHand()
            sim.begin(0)
            meta, o_count, k_rand, silence_next, rail_nan = [], 0, 0, False, False
            for idx, (kind, t, c) in enumerate(script):
                block = "fixed" if o_count < n_fixed else "rail" if o_count < n_fixed + n_rail else "random"
                if kind == "T":
                    sim.tick(t)
                elif kind == "O":
                    o_count += 1
                    meta.append(dict(block=block, kind="O", cmd="", ok="", silence=silence_next and block == "random",
                                     line="O " + " ".join(str(sim.pulses.get((j.board, j.channel), 0)) for j in P.JOINTS)))
                    if block == "random":
                        if silence_next:
                            silence_next = False
                        else:
                            k_rand += 1
                            silence_next = (k_rand - 1) % 60 == 59
                elif kind == "R":
                    sim.rail_v = float(c)
                    rail_nan = c.strip().lower() == "nan"
                elif kind == "B":
                    b, s = c.split()
                    sim.boards_answer[int(b)] = s != "0"
                    sim.boards_reset[int(b)] = s == "2"
                else:
                    ok, reply = sim.handle(c, t)
                    if reply is not None:
                        meta.append(dict(block=block, kind="C", cmd=c, ok=int(ok), silence=silence_next and block == "random",
                                         rail_nan=rail_nan, line=f"{int(ok)} {reply}"))
            assert [m["line"] for m in meta] == py, "line walk diverged from _simulated"
            assert len(fw) == len(py), (seed, len(fw), len(py))
            bad = [i for i, (f, p) in enumerate(zip(fw, py)) if not ns["_same"](f, p)]
            seeds[seed] = {"lines": len(py), "fw_lines": len(fw), "mismatches": len(bad), "sanitizer_stderr_bytes": len(err)}
            for i, m in enumerate(meta):
                c = m["cmd"]
                body_txt = m["line"][2:]
                if m["kind"] == "O":
                    cls = "O"
                elif body_txt in FRAMING_REPLIES:
                    cls = "framing"  # LineReader framing and dispatcher-level syntax refusals
                else:
                    head = c.lstrip()[:1].upper()
                    cls = head if head and head in "SPCQHE" else "VLX" if head and head in "VLX" else "framing"
                clamp = re.search(r"clamped=(\d+)", body_txt)
                clamped = bool(clamp and int(clamp.group(1)) > 0) or body_txt.endswith(" clamped")
                rows.append({"seed": seed, "i": i, "block": m["block"], "silence": int(bool(m["silence"])), "kind": m["kind"],
                             "cls": cls, "ok": m["ok"], "match": int(i not in bad),
                             "nan": int(m["kind"] == "C" and ("nan" in c.lower() or "nan" in body_txt.lower() or m["rail_nan"])),
                             "clamped": int(m["kind"] == "C" and clamped),
                             "reply": body_txt[:80] if m["kind"] == "C" else ""})
        DATA.mkdir(exist_ok=True)
        with open(DATA / "replay_lines.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print("wrote data/replay_lines.csv")
        total = sum(s["lines"] for s in seeds.values())
        dump("replay_summary.json", {
            "sha": sha, "seeds": seeds, "total_lines": total, "total_mismatches": sum(s["mismatches"] for s in seeds.values()),
            "n_fixed_commands": n_fixed, "n_rail_items": n_rail, "compiler": cxx, "flags": flags,
            "oracle": "tests/test_app.py:_same (a == b)", "script": "tests/test_app.py:_script(seed)",
            "simulator": "tests/test_app.py:_simulated -> app/sim.py SimulatedHand",
        })
    finally:
        for k in [k for k in sys.modules if k.split(".")[0] in ("cad", "app")]:
            del sys.modules[k]
        sys.modules.update(saved)
        shutil.rmtree(tmp, ignore_errors=True)


# --- fig05: guide build artefacts -------------------------------------------------------
def guide() -> None:
    import pymupdf

    out = {}
    for tag, sha in (("R14", GUIDE_R14), ("R15", GUIDE_R15)):
        listing = git("ls-tree", "-r", "-l", sha, "--", "docs/guide/")
        sizes = {}
        for ln in listing.splitlines():
            meta, path = ln.split("\t")
            sizes[path] = int(meta.split()[3])
        svgs = [p for p in sizes if p.startswith("docs/guide/img/") and p.endswith(".svg")]
        prefix = Counter((Path(p).name.split("-")[0] + "-") if "-" in Path(p).name else "standalone" for p in svgs)
        html = show(sha, "docs/guide/hand1-build-guide.html").decode()
        pdf_bytes = show(sha, "docs/guide/hand1-build-guide.pdf")
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        boxes = Counter(tuple(round(v, 2) for v in page.mediabox) for page in doc)
        title = re.search(r"<title>([^<]*)</title>", html).group(1)
        loc = {}
        for name in ("render", "solids", "scene", "figs", "data", "book", "pages", "__main__"):
            loc[name] = show(sha, f"tools/guide/{name}.py").count(b"\n")
        # Page map in reading order: stage tab, running-head section and the steps on each page.
        chunks = [c for c in re.split(r"(?=<div class=(?:'page cover'|page) )", html) if c.startswith("<div class=")]
        page_map, step_no = [], 0
        for k, c in enumerate(chunks, start=1):
            tab = re.search(r"data-tab='([^']*)'", c[:200])
            head = re.search(r"<div class=head>(.*?)</div>", c, re.S)
            spans = [s.strip() for s in re.findall(r">([^<]+)<", head.group(0)) if s.strip()] if head else []
            titles = re.findall(r"<section class=[^>]*>.*?<h3>([^<]*)", c, re.S)
            nums = list(range(step_no + 1, step_no + 1 + len(titles)))
            step_no += len(titles)
            h1 = re.search(r"<h1>([^<]*)", c)
            page_map.append({"page": k, "tab": tab.group(1) if tab else None,
                             "section": spans[-1] if len(spans) > 1 else ("cover" if k == 1 else None),
                             "h1": h1.group(1).strip() if h1 else None, "steps": nums, "step_titles": titles,
                             "imgs": len(re.findall(r"<img\b", c))})
        out[tag] = {
            "sha": sha, "html_bytes": sizes["docs/guide/hand1-build-guide.html"],
            "pdf_bytes": sizes["docs/guide/hand1-build-guide.pdf"],
            "svg_count": len(svgs), "svg_bytes": sum(sizes[p] for p in svgs), "svg_by_prefix": dict(prefix),
            "html_pages": len(chunks), "html_steps": step_no, "page_map": page_map,
            "img_placements": len(re.findall(r"<img\b", html)), "title": title, "pdf_title": doc.metadata.get("title", ""),
            "pdf_pages": doc.page_count, "mediaboxes": {" ".join(map(str, k)): v for k, v in boxes.items()},
            "tools_guide_loc": loc, "tools_guide_loc_total": sum(loc.values()),
        }
    dump("guide_build.json", out)


# --- fig07a: Chrome measure() gate on the committed HTML --------------------------------
def _measure_js(sha: str) -> str:
    src = show(sha, "tools/guide/__main__.py").decode()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "MEASURE":
            return ast.literal_eval(node.value)
    raise KeyError("MEASURE")


def _chrome_dump(html_dir: Path, source: str, tmp: Path) -> str:
    probe = tmp / "measure.html"
    probe.write_text(source)
    dom = subprocess.run(
        [CHROME, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp / 'profile'}",
         "--virtual-time-budget=20000", "--dump-dom", probe.as_uri()],
        check=True, capture_output=True, text=True, timeout=600).stdout
    return re.search(r"<pre id=\"measure\">(.*?)</pre>", dom, re.S).group(1)


def measure() -> None:
    version = subprocess.run([CHROME, "--version"], capture_output=True, text=True).stdout.strip()
    out = {"chrome": version}
    for tag, sha in (("R14", GUIDE_R14), ("R15", GUIDE_R15)):
        js = _measure_js(sha)
        # Unrounded twin: the same script with the two toFixed(1) roundings removed.
        js_raw = js.replace(".toFixed(1)", "")
        assert js_raw.count("toFixed") == 0 and js.count(".toFixed(1)") == 2
        tmp = Path(tempfile.mkdtemp(prefix="p10_measure_"))
        try:
            archive(sha, ["docs/guide"], tmp)
            html = tmp / "docs/guide/hand1-build-guide.html"
            base = f'<base href="{html.parent.resolve().as_uri()}/">'
            text = html.read_text()
            res = {}
            for kind, script in (("gate", js), ("raw", js_raw)):
                source = text.replace("<head>", "<head>" + base, 1).replace("</body>", script + "</body>")
                sub = tmp / kind
                sub.mkdir()
                res[kind] = json.loads(_chrome_dump(html.parent, source, sub))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        gate, raw = res["gate"], res["raw"]
        assert [g[0] for g in gate] == [r[0] for r in raw]
        pages = []
        for k, (g, r) in enumerate(zip(gate, raw), start=1):
            # Reading order; the cover carries no id, the other pages are id=p2 ... id=p73.
            assert g[0] in ("", f"p{k}"), (k, g[0])
            pages.append({"page": k, "id": g[0], "slack_gate_mm": g[1], "slack_raw_mm": r[1],
                          "steps_gate_mm": g[2], "steps_raw_mm": r[2]})
        mism = [p["page"] for p in pages if round(p["slack_raw_mm"] + 0.0, 1) != p["slack_gate_mm"]
                and abs(round(p["slack_raw_mm"], 1) - p["slack_gate_mm"]) > 0.05001]
        out[tag] = {"sha": sha, "pages": pages, "n_pages": len(pages),
                    "max_slack_gate_mm": max(p["slack_gate_mm"] for p in pages), "rounding_mismatch_pages": mism}
    dump("guide_measure.json", out)


# --- fig07b: step_height() estimates, recorded while the R14 guide is rebuilt ----------
STEP_PROBE = r'''
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from tools.guide import data as D
from tools.guide import pages
sha, date = sys.argv[1], sys.argv[2]
D.source_revision = lambda: (sha, date)
seen = []
orig = pages.step_height
def rec(step):
    h = orig(step)
    seen.append({"obj": id(step), "stage": step.stage, "n": step.n, "title": step.title, "estimate_mm": h})
    return h
pages.step_height = rec
doc, figs = pages.build()
committed = Path("docs/guide/hand1-build-guide.html").read_text()
print(json.dumps({"steps": seen, "html_identical": doc == committed, "n_figs": len(figs),
                  "content_hash": pages.content_hash(doc)}))
'''


def steps() -> None:
    py = TKHAND / ".venv" / "bin" / "python"
    sha = GUIDE_R14
    src = show(sha, "tools/guide/data.py").decode()
    # The cover stamp is `git log -1 --format="%h %cs" -- SOURCES` (tools/guide/data.py:38-43); the archive has
    # no .git, so the probe is handed the same answer computed here, read-only, against the pinned commit.
    sources = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                   if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SOURCES")
    stamp = git("log", "-1", "--format=%h %cs", sha, "--", *sources).split()
    tmp = Path(tempfile.mkdtemp(prefix="p10_steps_"))
    try:
        listing = [p for p in git("ls-tree", "--name-only", sha).split()]
        archive(sha, listing, tmp)
        (tmp / "probe.py").write_text(STEP_PROBE)
        env = {**os.environ, **QUIET, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MPLBACKEND": "Agg"}
        run = subprocess.run([str(py), "probe.py", stamp[0], stamp[1]], cwd=tmp, env=env, capture_output=True,
                             text=True, timeout=3600)
        assert run.returncode == 0, run.stderr[-3000:]
        res = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    res.update({"sha": sha, "stamp": " ".join(stamp), "python": "tkhand project venv (trimesh, manifold3d)"})
    # Each step is estimated exactly once, in reading order; the object ids only served that check.
    assert len({s["obj"] for s in res["steps"]}) == len(res["steps"])
    for s in res["steps"]:
        del s["obj"]
    dump("guide_steps.json", res)


# --- fig07c: ink-bottom slack read from the printed R14 PDF ---------------------------
def ink() -> None:
    import numpy as np
    import pymupdf

    sha = GUIDE_R14
    doc = pymupdf.open(stream=show(sha, "docs/guide/hand1-build-guide.pdf"), filetype="pdf")
    dpi = 300
    mm_px = dpi / 25.4
    rows = []
    for k, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
        a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
        # Text column only: 15 mm side margins, which also drops the stage tab at the right edge.
        x0, x1 = int(round(15.0 * mm_px)), int(round((215.9 - 15.0) * mm_px))
        ink_rows = (a[:, x0:x1] < 245).any(axis=1)
        h = a.shape[0]
        # The footer sits 7 mm above the page edge; take the last band of ink below 250 mm as the footer.
        start = int(round(250.0 * mm_px))
        r = np.flatnonzero(ink_rows[start:]) + start
        if k == 1 or r.size == 0:
            rows.append({"page": k, "footer_top_mm": None, "content_bottom_mm": None, "ink_slack_mm": None})
            continue
        # Footer band = contiguous ink rows ending at the lowest ink row (gaps under 1 mm bridged).
        band_end = r[-1]
        top = band_end
        gap = int(round(1.0 * mm_px))
        idx = len(r) - 1
        while idx > 0 and r[idx] - r[idx - 1] <= gap:
            idx -= 1
        top = r[idx]
        above = np.flatnonzero(ink_rows[: top - 1])
        # Exclude the running head (top 19 mm) from the content search.
        above = above[above > int(round(19.0 * mm_px))]
        if above.size == 0:
            rows.append({"page": k, "footer_top_mm": top / mm_px, "content_bottom_mm": None, "ink_slack_mm": None})
            continue
        bottom = above[-1] + 1
        rows.append({"page": k, "footer_top_mm": round(top / mm_px, 3), "content_bottom_mm": round(bottom / mm_px, 3),
                     "ink_slack_mm": round((bottom - top) / mm_px, 3), "page_height_px": h})
    dump("guide_pdf_ink.json", {"sha": sha, "dpi": dpi, "threshold": "gray < 245", "pages": rows,
                                 "method": "PyMuPDF raster at 300 dpi; ink rows within the 15 mm text column; "
                                           "footer = lowest contiguous ink band below 250 mm; content = last ink "
                                           "row above it and below the 19 mm running head"})


# --- fig08: council ledger ---------------------------------------------------------------
# The paper anonymises its reviewers (sections/manifest.json:
# zero_reviewer_codenames_anonymized_seats_A_B_C), so no reviewer identity is written in this
# folder. The audit's seat_model ids and report-file suffixes are recognised by the first 16 hex
# digits of their SHA-256, and the cached JSON names reports by seat letter only.
SEAT_OF_MODEL = {"005912bee6ee4543": "A", "4e194029696a3611": "B", "06dfe89ec35c251b": "C"}
SEAT_OF_SUFFIX = {"e12ce8285efc67c6": "A", "1b6405d1ef5a8161": "B", "28d79d50ff515a79": "C"}
REPORT_TEMPLATE = "reports/council-r{round}-hand1-{track}-<seat {seat} file>.md"


def _key(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def _seat_leaks(text: str) -> list[str]:
    """Reviewer identities in `text`: a concrete council report file name, or any token (or
    dash-separated part of one) whose key is a seat key."""
    hits = ["report file name"] if re.search(r"council-r\d+-hand1-", text) else []
    keys = set(SEAT_OF_MODEL) | set(SEAT_OF_SUFFIX)
    for tok in set(re.findall(r"[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*", text)):
        hits += ["seat key" for part in {tok, *tok.split("-")} if _key(part) in keys]
    return hits


def _report(rnd: int, track: str, seat: str) -> Path:
    """The seat's report for one round and track (a non-existent path if there is none)."""
    prefix = f"council-r{rnd}-hand1-{track}-"
    for p in sorted((AUDIT / "reports").glob(prefix + "*.md")):
        if SEAT_OF_SUFFIX.get(_key(p.name[len(prefix):-3])) == seat:
            return p
    return AUDIT / "reports" / f"{prefix}<no seat {seat} report>.md"


def council() -> None:
    rows = list(csv.DictReader(open(AUDIT / "council_scores.tsv"), delimiter="\t"))
    seen, ledger = set(), []
    for r in rows:
        if (r.get("repo") or "") != "hand1" or r["slice"] not in ("firmware-app", "cad-guide"):
            continue
        seat = SEAT_OF_MODEL.get(_key((r["seat_model"] or "").split("/")[-1]))
        if seat is None:
            continue
        key = (int(r["round"]), r["slice"], seat)
        if key in seen:
            continue
        seen.add(key)
        ledger.append({"round": key[0], "track": r["slice"], "seat": key[2], "sha": r["sha"], "score": int(r["score"]),
                       "verdict": r["verdict"], "critical": int(r["critical"] or 0), "major": int(r["major"] or 0),
                       "minor": int(r["minor"] or 0)})
    keep = [x for x in ledger if (x["track"] == "firmware-app" and x["round"] <= 33) or
            (x["track"] == "cad-guide" and x["round"] <= 15)]
    # Every plotted score is checked against the 'Score' line of its report, and every finding count against
    # the severities the report itself lists; the report wins where the TSV disagrees.
    checked, conflicts, count_fixes = 0, [], []
    for x in keep:
        rep = _report(x["round"], x["track"], x["seat"])
        if not rep.exists():
            conflicts.append({**x, "issue": "report missing"})
            continue
        text = rep.read_text()
        m = re.search(r"Score[^0-9\n]{0,12}(\d+)\s*/\s*10", text)
        checked += 1
        if not m or int(m.group(1)) != x["score"]:
            conflicts.append({"round": x["round"], "track": x["track"], "seat": x["seat"], "tsv": x["score"],
                              "report": int(m.group(1)) if m else None})
        counts = _severity_counts(text)
        tsv = (x["critical"], x["major"], x["minor"])
        if counts != tsv:
            count_fixes.append({"round": x["round"], "track": x["track"], "seat": x["seat"],
                                "tsv_critical_major_minor": list(tsv), "report_critical_major_minor": list(counts)})
            x["critical"], x["major"], x["minor"] = counts
    # Seats with no ledger row (the round's report was never finalised) stay as gaps in the plot.
    gaps = []
    for track, last in (("firmware-app", 33), ("cad-guide", 15)):
        for rnd in range(1, last + 1):
            for seat in "ABC":
                if not any(x["track"] == track and x["round"] == rnd and x["seat"] == seat for x in keep):
                    rep = _report(rnd, track, seat)
                    score_line = next((ln.strip() for ln in rep.read_text().splitlines() if "**Score" in ln), None) \
                        if rep.exists() else None
                    gaps.append({"track": track, "round": rnd, "seat": seat, "report_exists": rep.exists(),
                                 "score_line": score_line})
    dump("council_ledger.json", {
        "seat_map": "A, B, C = the three blind seats (fixed across rounds)",
        "source": "council_scores.tsv rows for repo hand1 (first row per round/track/seat), each checked against "
                  "its report " + REPORT_TEMPLATE + " in the 2026-12-07 audit directory",
        "rows": keep, "scores_checked_against_reports": checked, "score_conflicts": conflicts,
        "finding_counts_corrected_from_reports": count_fixes, "missing_seats": gaps,
        "firmware_frozen_from_round": _freeze_round(keep),
    })


SEV_LINE = re.compile(r"^\s*[-*]\s*\*\*Severity:?\*\*:?\s*`?(critical|major|minor)\b", re.I | re.M)
SEV_HEAD = re.compile(r"^#{3,4}\s.*?(?:[\[(](critical|major|minor)\b|\]\s*(critical|major|minor)\b)", re.I | re.M)


def _severity_counts(text: str) -> tuple[int, int, int]:
    """(critical, major, minor) findings a report lists: one '**Severity:**' line per finding, or, in the
    reports written without those lines, the severity tag in each finding's heading."""
    hits = [m.group(1).lower() for m in SEV_LINE.finditer(text)]
    if not hits:
        hits = [(m.group(1) or m.group(2)).lower() for m in SEV_HEAD.finditer(text)]
    return tuple(hits.count(s) for s in ("critical", "major", "minor"))


def _freeze_round(keep) -> dict:
    """First firmware-app round whose reviewed commit already has the R31 firmware/ tree byte for byte."""
    shas = {x["round"]: x["sha"] for x in keep if x["track"] == "firmware-app"}
    first = None
    for rnd in sorted(shas, reverse=True):
        try:
            same = same_tree(shas[rnd], FW_SHA, "firmware/")
        except Exception:
            same = False
        if not same:
            break
        first = rnd
    return {"round": first, "sha": shas.get(first), "identical_through": max(shas)}


if __name__ == "__main__":
    jobs = {"fw": fw_inventory, "replay": replay, "guide": guide, "measure": measure, "steps": steps,
            "ink": ink, "council": council}
    want = sys.argv[1:] or ["all"]
    for name in (list(jobs) if want == ["all"] else want):
        jobs[name]()

"""Figure 5: the publishing pipeline of the hand1 build guide (`python -m tools.guide`)
with its two build-refusal gates, and what each stage produced at the pinned
Round 14 (764b939) and at Round 15 (031f657).

Spine: five stages and two gates, in the order tools/guide/__main__.py:84-112
runs them. Left: what each gate does when it refuses (exit status 1). Right: the
committed artefacts of each round, re-checked rather than copied:
  * byte, page, <img> and SVG counts, titles and PDF metadata from
    data/guide_build.json (`extract_data.py guide`, read-only git);
  * Gate 1 values from data/guide_measure.json: the committed HTML re-measured
    with the unmodified MEASURE script (__main__.py:50-61) in headless Chrome
    158.0.8127.108;
  * the 16-hex content hash recomputed here from the committed HTML with the
    algorithm of pages.py:1227-1231, then compared with the HTML <title> and with
    the PDF /Title parsed as pdf_title() (__main__.py:30-38) parses it;
  * commit topology (parent, files changed, last source commit, last img/
    commit) from read-only git against the tkhand repository.
Every printed line anchor is re-checked against 764b939 with `git show`.
"""

import ast
import hashlib
import os
import re
import subprocess

import _common as C

STEM = "fig05_guide_pipeline"
R14, R15 = "764b939", "031f657"
SRC = {R14: "1b875b0", R15: "e61408b"}          # last commit touching a guide source
IMG_LAST = "f5c417b"                            # last commit touching docs/guide/img
SRC_DATE = "2026-12-08"
MAIN, DATA_PY, FIGS, PAGES = ("tools/guide/%s.py" % m for m in ("__main__", "data", "figs",
                                                                 "pages"))
HTML, PDF, IMG = ("docs/guide/hand1-build-guide.html", "docs/guide/hand1-build-guide.pdf",
                  "docs/guide/img")
TESTS = "tests/test_guide.py"
CHROME = "Google Chrome 158.0.8127.108"
SOURCES = ("cad", "stl", "bom", "docs/assembly.md", "docs/wiring.md", "docs/calibration.md",
           "docs/safety.md", "docs/decisions.md", "docs/spec.md", "firmware", "app",
           "tools/loads.py", "tools/turns.py", "README.md")

ANCHORS = {  # (line, substring) at 764b939, for every anchor printed in the figure
    MAIN: ((30, "def pdf_title(data: bytes)"), (38, "return raw.decode(\"latin-1\")"),
           (41, "def print_pdf(html: Path, pdf: Path)"), (45, "--print-to-pdf={pdf}"),
           (47, ")  # fmt: skip"), (50, "MEASURE = \"\"\"<script>"),
           (58, ".toFixed(1)"), (64, "def measure(html: Path)"),
           (77, "--virtual-time-budget=20000"), (80, "return [tuple(row) for row in"),
           (95, "HTML.write_text(doc)"),
           (100, "over = [(page, mm) for page, mm, _ in measure(HTML) if mm > 0]"),
           (101, "if over:"), (103, "return 1"), (104, "print_pdf(HTML, PDF)"),
           (106, "want = pages.content_hash(doc)"), (107, "if want not in pdf_title(data):"),
           (109, "return 1")),
    DATA_PY: ((31, "SOURCES = (\"cad\", \"stl\", \"bom\""), (32, "\"README.md\")"),
              (38, "def source_revision()"), (41, "\"git\", \"log\", \"-1\""),
              (43, "return out[0], out[1]")),
    FIGS: ((73, "def key(self) -> str:"), (80, "return h.hexdigest()[:20]"),
           (118, "def write(self) -> bool:"), (121, "== self.key():"), (125, "return True")),
    PAGES: ((32, "PAGE_W, PAGE_H = 215.9, 279.4  # US Letter, mm"), (40, "HASH_SLOT = \"0\" * 16"),
            (49, "overflow: hidden"), (1227, "def content_hash(doc_html: str) -> str:"),
            (1231, "hexdigest()[:16]"), (1234, "def stamp(doc_html: str) -> str:"),
            (1235, "content_hash(doc_html)")),
    TESTS: ((369, "def test_committed_html_is_what_the_generator_writes("),
            (374, "def test_committed_pictures_are_the_generators("),
            (390, "def test_committed_pdf_was_printed_from_the_committed_html("),
            (393, "want = pages.content_hash(committed)"),
            (402, "def test_cover_names_the_source_revision("),
            (409, "def test_no_page_runs_past_its_footer():"),
            (413, "assert not over")),
}

# geometry (pt); Y(yt) converts a distance from the top edge
PILL_X0, PILL_W = 1.0, 104.0
SP_X0, SP_W = 114.0, 124.0
R14_X0, R14_W = 250.0, 108.0
R15_X0, R15_W = 368.0, 98.0
BOX_H, GATE_H, GATE_W, PILL_H = 31.0, 34.0, 84.0, 39.0
GAP, GAP_PASS = 9.0, 13.0
ROW1_TOP = 28.0
PITCH = 8.8
PAD = 5.5


def git(*args, check=True):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "-C", str(C.TKHAND)] + list(args), check=check,
                          capture_output=True, text=True, env=env)


def content_hash(doc_html):
    """pages.py:1227-1231, re-implemented to check the committed files."""
    blank = re.sub(r"(<title>[^<]* )[0-9a-f]{16}(</title>)", r"\g<1>" + "0" * 16 + r"\g<2>",
                   doc_html, count=1)
    return hashlib.sha256(blank.encode()).hexdigest()[:16]


def pdf_title(data):
    """__main__.py:30-38, re-implemented."""
    m = re.search(rb"/Title \((.*?)\)", data, re.S)
    if not m:
        return ""
    raw = m.group(1)
    if raw.startswith(b"\xfe\xff"):
        return re.sub(rb"\\(.)", rb"\1", raw)[2:].decode("utf-16-be", "replace")
    return raw.decode("latin-1")


def verify_sources():
    for path, exp in ANCHORS.items():
        C.check_source(R14, path, exp)
    assert C.git_show(R14, MAIN) == C.git_show(R15, MAIN)          # gates unchanged in R15
    lines = C.git_show(R14, DATA_PY).decode("utf-8").split("\n")
    tup = ast.literal_eval("".join(lines[30:32]).split("=", 1)[1].split("#")[0].strip())
    assert tup == SOURCES and len(SOURCES) == 14
    out = {}
    for sha in (R14, R15):
        parent = git("log", "-1", "--format=%p", sha).stdout.split()
        assert parent == [SRC[sha]], (sha, parent)
        changed = set(git("diff", "--name-only", SRC[sha], sha).stdout.split())
        assert changed == {HTML, PDF}, changed
        last_src = git("log", "-1", "--format=%h %cs", sha, "--", *SOURCES).stdout.split()
        assert last_src == [SRC[sha], SRC_DATE], last_src
        assert git("log", "-1", "--format=%h", sha, "--", IMG).stdout.strip() == IMG_LAST
        html = C.git_show(sha, HTML).decode("utf-8")
        title = re.search(r"<title>([^<]*)</title>", html).group(1)
        h = content_hash(html)
        assert title == "hand1 build guide %s %s" % (SRC[sha], h), title
        assert pdf_title(C.git_show(sha, PDF)) == title
        # the source commit is printed on the cover, once in the front matter and
        # in the footer of every page after the cover; nowhere else
        cover = html.count("<div class=ver><span>Generated from totalkinematics/hand1 at "
                           "<b>%s</b>, %s" % (SRC[sha], SRC_DATE))
        prose = html.count("at <b>%s</b> (%s)" % (SRC[sha], SRC_DATE))
        foot = html.count("<div class=foot><span>%s \u00b7 %s</span>" % (SRC[sha], SRC_DATE))
        assert (cover, prose, foot) == (1, 1, 72) == (1, 1, html.count("<div class=foot>"))
        assert html.count(SRC[sha]) == 1 + cover + prose + foot
        out[sha] = {"hash": h, "title": title, "footers": foot}
    assert git("diff", "--quiet", R14, R15, "--", IMG, check=False).returncode == 0
    return out


def load(ver):
    b = C.load_json("guide_build.json")
    m = C.load_json("guide_measure.json")
    assert m["chrome"] == CHROME
    for key, sha in (("R14", R14), ("R15", R15)):
        g = b[key]
        assert g["sha"] == sha and g["title"] == g["pdf_title"] == ver[sha]["title"]
        assert g["html_pages"] == g["html_steps"] == g["pdf_pages"] == 73
        assert g["img_placements"] == 289 and g["svg_count"] == 194
        assert g["mediaboxes"] == {"0.0 0.0 612.0 792.0": 73}
        assert sum(g["tools_guide_loc"].values()) == g["tools_guide_loc_total"]
        assert g["svg_by_prefix"] == b["R14"]["svg_by_prefix"]
        r = m[key]
        assert r["sha"] == sha and r["n_pages"] == len(r["pages"]) == 73
        assert r["rounding_mismatch_pages"] == []
        for p in r["pages"]:
            assert p["slack_gate_mm"] == round(p["slack_raw_mm"], 1)
        assert [p for p in r["pages"] if p["slack_gate_mm"] > 0] == []
        top = max(r["pages"], key=lambda p: p["slack_raw_mm"])
        assert top["page"] == 33 and top["slack_gate_mm"] == r["max_slack_gate_mm"] == -1.7
    assert b["R14"]["tools_guide_loc_total"] == 4599 and b["R15"]["tools_guide_loc_total"] == 4613
    assert b["R14"]["svg_bytes"] == b["R15"]["svg_bytes"] == 4063591
    assert ver[R14]["hash"] == "a94d2e40b9a49dbf" and ver[R15]["hash"] == "af7a30ed4d0050d5"
    assert ver[R14]["footers"] == ver[R15]["footers"] == 72
    p14 = {p["page"]: p for p in m["R14"]["pages"]}
    p15 = {p["page"]: p for p in m["R15"]["pages"]}
    moved = [k for k in p14 if p14[k]["slack_gate_mm"] != p15[k]["slack_gate_mm"]]
    assert moved == [34] and (p14[34]["slack_gate_mm"], p15[34]["slack_gate_mm"]) == (-23.0, -15.6)
    assert all(abs(p14[k]["slack_raw_mm"] - p15[k]["slack_raw_mm"]) < 1e-6 for k in p14 if k != 34)
    return b, m


def build():
    ver = verify_sources()
    b, m = load(ver)
    g14, g15 = b["R14"], b["R15"]
    M = "\u2212"

    gate1_top = ROW1_TOP + 3 * BOX_H + 3 * GAP
    rows = []                                   # (kind, top, height)
    yt = ROW1_TOP
    for kind in ("box", "box", "box", "gate", "box", "gate", "box"):
        h = BOX_H if kind == "box" else GATE_H
        rows.append((kind, yt, h))
        yt += h + (GAP_PASS if kind == "gate" else GAP)
    assert rows[3][1] == gate1_top
    last_bottom = rows[-1][1] + rows[-1][2]
    foot_yt = last_bottom + 11.0
    H_in = round((foot_yt + 7.5) / 72.0, 2)
    fig, ax, W, H = C.canvas("wide", H_in)
    assert R15_X0 + R15_W <= W - 1.5

    def Y(v):
        return H - v

    def fits(s, width, size=7.0, weight="normal"):
        w = C.layout_width(s, size, weight)
        assert w <= width, (s, round(w, 1), width)
        return s

    cx = SP_X0 + SP_W / 2

    # ------------------------------------------------------------ headers
    C.label(ax, cx, Y(7.0), fits("python -m tools.guide", SP_W, 7.5, "bold"), size=7.5,
            weight="bold")
    C.label(ax, cx, Y(16.5), fits("line anchors at %s" % R14, SP_W), color=C.SLATEDEEP)
    for x0, w, name, sha, g in ((R14_X0, R14_W, "Commit", R14, g14),
                                (R15_X0, R15_W, "Commit", R15, g15)):
        C.rich(ax, x0, Y(9.6), [(name, C.INK, "bold", 7.5), (sha, C.INK, "bold", 7.5)], va="baseline")
        C.label(ax, x0, Y(16.5), fits("tools/guide/: %s lines" % C.fmt_int(g["tools_guide_loc_total"]),
                                      w), color=C.SLATEDEEP, ha="left")
        ax.plot([x0, x0 + w], [Y(22.5)] * 2, color=C.HAIR, lw=C.LW_BOX, ls="-",
                solid_capstyle="butt", zorder=2)

    # ------------------------------------------------------------ spine nodes
    boxes = {
        0: ("neutral", "Repository sources", "cad, stl, bom, 6 docs, firmware, \u2026",
            "14 paths, data.py:31-32"),
        1: ("host", "SVG synthesis", "pure NumPy, 20-hex key per SVG",
            "figs.py:73-80, 118-125"),
        2: ("host", "Paginated HTML", "US Letter, 16-hex hash in <title>",
            "pages.py:1227-1235"),
        4: ("host", "Chrome print", "headless --print-to-pdf", "__main__.py:41-47, 104"),
        6: ("generated", "Committed outputs", "docs/guide/ HTML, PDF, img/",
            "re-tested: test_guide.py:369-413"),
    }
    gates = {3: ("Gate 1", "measure()"), 5: ("Gate 2", "pdf_title()")}
    inner = SP_W - 2 * PAD
    for i, (kind, top, h) in enumerate(rows):
        if kind == "box":
            role, title, a, bb = boxes[i]
            C.role_box(ax, SP_X0, Y(top + h), SP_W, h, role)
            C.label(ax, cx, Y(top + 6.6), fits(title, inner, 7.5, "bold"), size=7.5,
                    weight="bold")
            C.label(ax, cx, Y(top + 15.6), fits(a, inner))
            C.label(ax, cx, Y(top + 24.4), fits(bb, inner), color=C.SLATEDEEP)
        else:
            name, fn = gates[i]
            gc = Y(top + h / 2)
            C.diamond(ax, cx, gc, GATE_W, GATE_H, fc=C.WHITE, ec=C.SLATEDEEP)
            C.label(ax, cx, gc + 4.6, name, size=7.5, weight="bold")
            C.label(ax, cx, gc - 4.6, fn, color=C.SLATEDEEP)
            for s, size, wt, dy in ((name, 7.5, "bold", 4.6), (fn, 7.0, "normal", -4.6)):
                half_w = C.layout_width(s, size, wt) / 2
                corner = abs(dy) + 0.6 * size                # bbox half-height at va=center
                assert half_w / (GATE_W / 2) + corner / (GATE_H / 2) <= 1.0, s
    for (k0, t0, h0), (k1, t1, h1) in zip(rows[:-1], rows[1:]):
        C.route(ax, [(cx, Y(t0 + h0)), (cx, Y(t1))], color=C.INK, lw=C.LW_FLOW)

    # ------------------------------------------------------------ refusals
    pills = {
        3: ("exit 1 before printing", "if a page runs > 0.0 mm", "past its footer line",
            "__main__.py:64-80, 100-103"),
        5: ("exit 1 after printing", "if the PDF /Title lacks", "the HTML content hash",
            "__main__.py:30-38, 105-109"),
    }
    for i, txt in pills.items():
        _, top, h = rows[i]
        gc = top + h / 2
        pt = gc - PILL_H / 2
        C.box(ax, PILL_X0, Y(pt + PILL_H), PILL_W, PILL_H, fc=C.WHITE, ec=C.VERMILION, r=4.0)
        for j, s in enumerate(txt):
            wt = "bold" if j == 0 else "normal"
            C.label(ax, PILL_X0 + PAD, Y(pt + 6.2 + PITCH * j), fits(s, PILL_W - 2 * PAD, 7.0, wt),
                    weight=wt, color=C.SLATEDEEP if j == 3 else C.INK, ha="left")
        x_tip = PILL_X0 + PILL_W
        x_vtx = cx - GATE_W / 2
        C.route(ax, [(x_vtx, Y(gc)), (x_tip, Y(gc))], color=C.VERMILION, lw=C.LW_FLOW)
        C.label(ax, (x_tip + x_vtx) / 2, Y(gc) + 5.6, "fail", color=C.SLATEDEEP)
        C.label(ax, cx + 3.5, Y(top + h + GAP_PASS / 2), "pass", color=C.SLATEDEEP, ha="left")

    # ------------------------------------------------------------ round columns
    p14 = {p["page"]: p for p in m["R14"]["pages"]}
    n14 = sum(1 for p in m["R14"]["pages"] if p["slack_gate_mm"] > 0)
    n15 = sum(1 for p in m["R15"]["pages"] if p["slack_gate_mm"] > 0)
    mb = "612 \u00d7 792 pt" if list(g14["mediaboxes"]) == ["0.0 0.0 612.0 792.0"] else None
    cells = {
        0: (("last source commit %s" % SRC[R14], "on the cover and %d footers" % ver[R14]["footers"]),
            ("last source commit %s" % SRC[R15],)),
        1: (("%d SVG, %s B" % (g14["svg_count"], C.fmt_int(g14["svg_bytes"])),
             "img/ last changed in %s" % IMG_LAST),
            ("%d SVG, byte-identical" % g15["svg_count"],)),
        2: (("%s B, %d pages, %d <img>" % (C.fmt_int(g14["html_bytes"]), g14["html_pages"],
                                           g14["img_placements"]),
             "hash %s" % ver[R14]["hash"]),
            ("%s B, same counts" % C.fmt_int(g15["html_bytes"]), "hash %s" % ver[R15]["hash"])),
        3: (("%d of 73 pages over" % n14,
             "tightest p33, %s%.1f mm" % (M, -p14[33]["slack_gate_mm"])),
            ("%d of 73 pages over" % n15, "only p34 changed")),
        4: (("%d pages, %s B" % (g14["pdf_pages"], C.fmt_int(g14["pdf_bytes"])),
             "US Letter, %s" % mb),
            ("%d pages, %s B" % (g15["pdf_pages"], C.fmt_int(g15["pdf_bytes"])),)),
        5: (("/Title carries the hash",), ("/Title carries the hash",)),
        6: (("%s on top of %s" % (R14, SRC[R14]), "changes HTML and PDF only"),
            ("%s on top of %s" % (R15, SRC[R15]), "changes HTML and PDF only")),
    }
    for i, (kind, top, h) in enumerate(rows):
        yc = top + h / 2
        for x0, w, lines in ((R14_X0, R14_W, cells[i][0]), (R15_X0, R15_W, cells[i][1])):
            n = len(lines)
            for j, s in enumerate(lines):
                C.label(ax, x0, Y(yc + (j - (n - 1) / 2) * PITCH), fits(s, w),
                        color=C.INK if j == 0 else C.SLATEDEEP, ha="left")

    # ------------------------------------------------------------ notes
    # The honesty note in the series style (amber hairline frame, amberdeep text,
    # white ground), framed to the width of the refusal column it heads.
    note = ("Gates check publishing", "integrity, not physical", "buildability. Guide p72:",
            "\u201cNo hand has been built", "from these files yet.\u201d")
    note_h = (len(note) - 1) * PITCH + 2 * (0.6 * 7.0 + 3.0)
    C.box(ax, PILL_X0, Y(ROW1_TOP + note_h), PILL_W, note_h, fc=C.WHITE, ec=C.AMBER,
          r=0.3 * 7.0, z=7.5)
    for j, s in enumerate(note):
        C.label(ax, PILL_X0 + PAD, Y(ROW1_TOP + 3.0 + 0.6 * 7.0 + PITCH * j),
                fits(s, PILL_W - 2 * PAD), color=C.AMBERDEEP, ha="left", z=8.0)
    assert ROW1_TOP + note_h + 12.0 < rows[3][1] + GATE_H / 2 - PILL_H / 2
    foot = ("Gate 1 re-measured on the committed HTML in headless Chrome %s; "
            "hashes recomputed from the committed files." % CHROME.split()[-1])
    C.label(ax, PILL_X0, Y(foot_yt), fits(foot, W - 2.0), color=C.SLATEDEEP, ha="left")
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)

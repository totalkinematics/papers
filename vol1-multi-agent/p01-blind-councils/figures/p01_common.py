"""Shared data loader and house-style setup for the P01 figure suite.

Paper: "Strictly Blind Cross-Family Adversarial Councils" (Vol. I, P01).

Data provenance
---------------
Every per-review number plotted by the P01 figures is read from the council
score ledger ``council_scores.tsv`` under the paper's corpus lock
(Section 3, "Cohort Definitions and Data-Hygiene Audit"; Appendix A):

* the lock is the first 593 raw data lines (physical lines 2-594, header on
  line 1) present at 2026-12-08 18:58:26 EST; later appended lines are
  post-snapshot and ignored;
* three malformed physical lines are excluded: 278 (column-shifted
  tk1/power-bom-docs R10 Opus row on 4a86aa6) and 296 / 299 (the
  free-text continuation lines produced by the two NUL bytes in the
  glove1/firmware-app R17 Neon and Opus notes; lines 295 and 298 keep their
  numeric columns and are retained);
* the result is asserted against the manuscript: 590 reviews (200 Neon,
  196 Carbon, 194 Opus), 200 (slice, round) pairs, 193 complete triplets,
  176 blind triplets, 174 strict triplets, 17 pre-blind triplets.

The ledger path is resolved without any absolute path in this file: the
environment variable ``P01_COUNCIL_TSV`` wins; otherwise the vendored locked
snapshot ``evidence/council_scores.tsv`` inside this paper directory is used
(falling back to ``<t3>/scratch/2026-12-07-tk-full-audit/council_scores.tsv``).

Inferential statistics that need resampling (BCa and slice-cluster
intervals, permutation p-values) are quoted from the manuscript tables and
labelled as such in each figure script; everything countable is recomputed
here and asserted equal to the manuscript.
"""

from __future__ import annotations

import math
import os
import sys
import warnings
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent            # .../p01-blind-councils/figures
PAPER_DIR = HERE.parent                           # .../p01-blind-councils
_DESIGN_DIR = PAPER_DIR.parent.parent / "_design_system"
if str(_DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(_DESIGN_DIR))

import tk_plot_style as tk  # noqa: E402  (house style, imported from the shared design system)

TSV_NAME = "council_scores.tsv"
TSV_SUBDIR = ("scratch", "2026-12-07-tk-full-audit")
TSV_DISPLAY = "<t3>/scratch/2026-12-07-tk-full-audit/council_scores.tsv"

LOCK_TIMESTAMP = "2026-12-08 18:58:26 EST"
LOCK_DATA_LINES = 593                       # raw data lines at the lock (header excluded)
EXCLUDED_LINES = OrderedDict([              # physical 1-based line numbers
    (278, "column-shifted tk1/power-bom-docs R10 Opus row (commit 4a86aa6)"),
    (296, "continuation of line 295 (NUL split in glove1/firmware-app R17 Neon note)"),
    (299, "continuation of line 298 (NUL split in glove1/firmware-app R17 Opus note)"),
])

SEATS = ("N", "C", "O")
SEAT_MODEL = {
    "gemini-4-neon": "N",
    "gemini-4-carbon": "C",
    "claude-opus-5-5": "O",
}
SEAT_NAME = {"N": "Neon", "C": "Carbon", "O": "Opus"}
SEAT_LONG = {"N": "Gemini 4 Neon", "C": "Gemini 4 Carbon", "O": "Claude Opus 5.5"}
# Seat hues are the first three tk cycle colours (cobalt, vermilion, green),
# assigned so that the cross-family seat Opus takes vermilion: the agreement
# figure colours cross-family pairs vermilion as well, so one hue means
# "involves the Claude seat" throughout the suite. Each hue keeps its tk dash
# pattern, so seats stay distinct in greyscale and under CVD simulation.
# Green and vermilion are nearly isoluminant (L* 51.3 and 50.4), so Carbon and
# Opus are never told apart by fill alone: every figure adds a letter, name,
# marker or dash.
SEAT_COLOUR_NAME = {"N": "cobalt", "C": "green", "O": "vermilion"}
SEAT_COLOUR = {k: tk.TK_PALETTE[v] for k, v in SEAT_COLOUR_NAME.items()}
SEAT_MARKER = {"N": "o", "C": "s", "O": "^"}
SEAT_LS = {k: tk.linestyle_for(v) for k, v in SEAT_COLOUR_NAME.items()}

# Boundary rounds inside the canonical blind cohort (Section 3).
KEYWORD_FALSE_POSITIVE = ("hand1", "cad-guide", 1)        # "blind crimp well"
HYBRID_ROUND = ("dog1", "firmware-pi-sim-app", 4)         # N, C anchored; O blind
# Single-round blind re-audit of commit 55b916e (the natural A/B control).
CONTROL_SLICE = ("tk1", "power-bom-docs-blind")
ANCHORED_TWIN = ("tk1", "power-bom-docs", 3)              # same commit, pre-blind
CONTROL_ROUND = ("tk1", "power-bom-docs-blind", 1)
AB_COMMIT = "55b916e"

# Dispatch log (Section 3: 625 dispatches = 74 pre-blind + 9 transitional +
# 542 blind after the 2026-12-07 15:37 EST cutoff; 16 retries, 0 errors).
DISPATCH_NAME = "council_tasks.json"
DISPATCH_DISPLAY = "<t3>/scratch/2026-12-07-tk-full-audit/council_tasks.json"
CUTOFF_DISPLAY = "2026-12-07 15:37 EST"

# Slice order used by every per-slice figure: repository, then slice name.
REPO_ORDER = ("tk1", "hand1", "glove1", "dog1", "robotics-builds", "site")

EXPECTED = {
    "reviews": 590, "seat_reviews": {"N": 200, "C": 196, "O": 194},
    "pairs": 200, "complete": 193, "blind": 176, "strict": 174, "preblind": 17,
    "clean_preblind": 18, "pass10": 60,
    "incomplete": {
        ("dog1", "firmware-pi-sim-app", 1): "N",
        ("glove1", "cad-docs", 1): "N",
        ("glove1", "firmware-app", 1): "NC",
        ("glove1", "firmware-app", 10): "NO",
        ("hand1", "firmware-app", 16): "NC",
        ("tk1", "power-bom-docs", 1): "N",
        ("tk1", "power-bom-docs", 10): "NC",
    },
    "slice_reviews": {
        ("dog1", "cad-docs"): 24, ("dog1", "firmware-pi-sim-app"): 91,
        ("glove1", "cad-docs"): 31, ("glove1", "firmware-app"): 94,
        ("hand1", "cad-guide"): 39, ("hand1", "firmware-app"): 92,
        ("robotics-builds", "full"): 27, ("site", "site-full"): 9,
        ("tk1", "cad-spec"): 33, ("tk1", "control-skills"): 27,
        ("tk1", "power-bom-docs"): 60, ("tk1", "power-bom-docs-blind"): 3,
        ("tk1", "sim-kinebench-ios"): 60,
    },
}


# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------
def _font_dir_candidates():
    env = os.environ.get("TK_FONT_DIR")
    if env:
        yield Path(env)
    home = Path.home()
    for rel in (("Library", "Fonts"), (".local", "share", "fonts"), (".fonts",)):
        yield home.joinpath(*rel)
    for sysdir in ("/Library/Fonts", "/usr/share/fonts/truetype/inter", "/usr/local/share/fonts"):
        yield Path(sysdir)


def setup_style():
    """Apply the tk house style with Inter (TrueType) and make any
    TkStyleWarning fatal, so that a figure can only be written clean."""
    warnings.simplefilter("error", tk.TkStyleWarning)
    font_dir = None
    for cand in _font_dir_candidates():
        if (cand / "Inter-Regular.ttf").is_file():
            font_dir = str(cand)
            break
    family = tk.apply_tk_style(font_dir=font_dir, strict=True)
    if family != "Inter":
        raise RuntimeError("Inter is required for the P01 figures (got %r)" % family)
    import matplotlib
    matplotlib.rcParams["svg.hashsalt"] = "p01"
    # The house style maps the mathtext rm/it/bf/sf slots to Inter but leaves
    # \mathcal on the system "cursive" stack. No P01 figure uses \mathcal;
    # pointing that slot at Inter as well keeps every mathtext slot on Inter
    # and stops matplotlib logging a weight-fallback notice for a script face
    # (Apple Chancery on macOS) every time mathtext loads its fonts.
    matplotlib.rcParams["mathtext.cal"] = family
    # The cap-centred text helpers below assume Inter's metrics.
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    prop = FontProperties(family=family)
    for glyph, (lo, hi) in (("H", (0.0, CAP_EM)), ("\u2020", DAGGER_EM)):
        e = TextPath((0, 0), glyph, size=1.0, prop=prop).get_extents()
        assert abs(e.y0 - lo) < 2e-3 and abs(e.y1 - hi) < 2e-3, (glyph, e)
    return family


# ---------------------------------------------------------------------------
# Ledger
# ---------------------------------------------------------------------------
def tsv_path():
    env = os.environ.get("P01_COUNCIL_TSV")
    if env:
        return Path(env)
    candidates = [PAPER_DIR / "evidence" / TSV_NAME,
                  PAPER_DIR.parents[3].joinpath(*TSV_SUBDIR, TSV_NAME),
                  Path.home().joinpath(".t3", *TSV_SUBDIR, TSV_NAME)]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError("council ledger not found; set P01_COUNCIL_TSV (expected evidence/%s or %s)"
                            % (TSV_NAME, TSV_DISPLAY))


class Review(object):
    __slots__ = ("line", "round", "repo", "slice", "sha", "seat", "score", "verdict",
                 "crit", "major", "minor", "imp", "note")

    def __init__(self, line, fields):
        self.line = line
        self.round = int(fields[0])
        self.repo = fields[1]
        self.slice = fields[2]
        self.sha = fields[3]
        self.seat = SEAT_MODEL[fields[4].split("/")[-1]]
        self.score = int(fields[5])
        self.verdict = fields[6]
        self.crit, self.major, self.minor, self.imp = (int(v) for v in fields[7:11])
        self.note = fields[11]

    @property
    def key(self):
        return (self.repo, self.slice, self.round)

    @property
    def strict_defects(self):
        return self.crit + self.major + self.minor

    @property
    def cm(self):
        return self.crit + self.major


def load_reviews(path=None):
    """The 590 locked reviews as a list of Review objects (ledger order)."""
    path = Path(path) if path else tsv_path()
    raw = path.read_bytes()
    lines = raw.split(b"\n")
    header = lines[0].decode("utf-8").rstrip("\r").split("\t")
    assert header == ["round", "repo", "slice", "sha", "seat_model", "score", "verdict",
                      "critical", "major", "minor", "improvement", "note"], header
    if len(lines) < LOCK_DATA_LINES + 1:
        raise ValueError("ledger shorter than the corpus lock")
    out = []
    for phys in range(2, LOCK_DATA_LINES + 2):          # physical lines 2..594
        text = lines[phys - 1].decode("utf-8", errors="replace").replace("\x00", "").rstrip("\r")
        fields = text.split("\t")
        if phys in EXCLUDED_LINES:
            # Assert the exclusion still targets the malformed line it names.
            assert len(fields) != 12, (phys, "expected malformed line")
            continue
        assert len(fields) == 12, (phys, len(fields))
        out.append(Review(phys, fields))
    _check_reviews(out)
    return out


def _check_reviews(reviews):
    assert len(reviews) == EXPECTED["reviews"], len(reviews)
    seat_n = Counter(r.seat for r in reviews)
    assert dict(seat_n) == EXPECTED["seat_reviews"], seat_n
    keys = Counter((r.key, r.seat) for r in reviews)
    assert max(keys.values()) == 1, "duplicate (round, repo, slice, seat) keys"
    slice_n = Counter((r.repo, r.slice) for r in reviews)
    assert dict(slice_n) == EXPECTED["slice_reviews"], slice_n
    # Score-verdict integrity (Section 3): x = 10 iff PASS_10.
    assert all((r.score == 10) == (r.verdict == "PASS_10") for r in reviews)
    assert sum(r.score == 10 for r in reviews) == EXPECTED["pass10"]


def group_rounds(reviews):
    """{(repo, slice, round): {seat: Review}} in a stable order."""
    rounds = OrderedDict()
    for r in sorted(reviews, key=lambda r: (slice_rank((r.repo, r.slice)), r.round)):
        rounds.setdefault(r.key, {})[r.seat] = r
    return rounds


def slice_rank(slice_key):
    repo, name = slice_key
    return (REPO_ORDER.index(repo), name)


def is_blind_round(seats):
    """Canonical tag: any seat's ledger note contains 'BLIND' (case-insensitive
    substring, which is how hand1/cad-guide R1 matched via 'blind crimp well')."""
    return any("blind" in r.note.lower() for r in seats.values())


class Corpus(object):
    """Locked corpus plus the paper's cohorts."""

    def __init__(self, path=None):
        self.reviews = load_reviews(path)
        self.rounds = group_rounds(self.reviews)
        self.complete = OrderedDict((k, v) for k, v in self.rounds.items() if len(v) == 3)
        self.incomplete = OrderedDict((k, v) for k, v in self.rounds.items() if len(v) < 3)
        self.blind = OrderedDict((k, v) for k, v in self.complete.items() if is_blind_round(v))
        self.preblind = OrderedDict((k, v) for k, v in self.complete.items() if k not in self.blind)
        self.strict = OrderedDict((k, v) for k, v in self.blind.items()
                                  if k not in (KEYWORD_FALSE_POSITIVE, HYBRID_ROUND))
        self.clean_preblind = OrderedDict(
            (k, v) for k, v in self.complete.items()
            if k not in self.strict and k != HYBRID_ROUND)
        self._check()

    def _check(self):
        e = EXPECTED
        assert len(self.rounds) == e["pairs"], len(self.rounds)
        assert len(self.complete) == e["complete"], len(self.complete)
        assert len(self.blind) == e["blind"], len(self.blind)
        assert len(self.strict) == e["strict"], len(self.strict)
        assert len(self.preblind) == e["preblind"], len(self.preblind)
        assert len(self.clean_preblind) == e["clean_preblind"], len(self.clean_preblind)
        inc = {k: "".join(s for s in SEATS if s in v) for k, v in self.incomplete.items()}
        assert inc == e["incomplete"], inc
        # Invariant I1: identical commit across the three seats of every triplet.
        assert all(len({r.sha for r in v.values()}) == 1 for v in self.complete.values())
        assert KEYWORD_FALSE_POSITIVE in self.blind and HYBRID_ROUND in self.blind

    def slices(self):
        """Slice keys in figure order."""
        return sorted({(k[0], k[1]) for k in self.rounds}, key=slice_rank)


# ---------------------------------------------------------------------------
# Small statistics helpers (closed form only)
# ---------------------------------------------------------------------------
def wilson(k, n, z=1.959963984540054):
    """Wilson score 95% interval for k/n, as fractions."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def shapley3(v):
    """Exact three-player Shapley values for a characteristic function given as
    {frozenset: value} over subsets of SEATS (v(empty) = 0)."""
    from itertools import permutations
    phi = {m: 0.0 for m in SEATS}
    perms = list(permutations(SEATS))
    for order in perms:
        acc = frozenset()
        for m in order:
            phi[m] += v[acc | {m}] - v[acc]
            acc = acc | {m}
    return {m: phi[m] / len(perms) for m in SEATS}


def subsets():
    """The seven non-empty seat subsets in the paper's table order."""
    return [frozenset(s) for s in (("N",), ("C",), ("O",), ("N", "C"), ("N", "O"),
                                   ("C", "O"), ("N", "C", "O"))]


def subset_label(s):
    return "+".join(m for m in SEATS if m in s)


def out_stem(name):
    """Output stem inside figures/ for save_tk_fig."""
    return str(HERE / name)


def assert_close(value, expected, tol, what):
    """Fail loudly when a recomputed number departs from the manuscript."""
    if not abs(float(value) - float(expected)) <= tol:
        raise AssertionError("%s: recomputed %r, manuscript %r" % (what, value, expected))


# ---------------------------------------------------------------------------
# Derived statistics (closed form). Each figure script asserts its plotted
# numbers against the manuscript tables.
# ---------------------------------------------------------------------------
PAIRS = (("N", "C"), ("N", "O"), ("C", "O"))
PAIR_NAME = {p: "%s\u2013%s" % (SEAT_NAME[p[0]], SEAT_NAME[p[1]]) for p in PAIRS}
PAIR_SHORT = {p: "%s\u2013%s" % p for p in PAIRS}


def signature(seats, pred):
    """Seats of one round for which pred(review) holds."""
    return frozenset(m for m in SEATS if pred(seats[m]))


def signature_counts(rounds, pred):
    return Counter(signature(v, pred) for v in rounds.values())


def coverage(rounds, pred):
    """Council-relative coverage of T = rounds flagged by at least one seat.
    Returns (|T|, {subset: rounds of T flagged by the subset}, Shapley shares)."""
    target = [v for v in rounds.values() if any(pred(v[m]) for m in SEATS)]
    counts = OrderedDict()
    game = {frozenset(): 0.0}
    for s in subsets():
        counts[s] = sum(any(pred(v[m]) for m in s) for v in target)
        game[s] = counts[s] / float(len(target))
    return len(target), counts, shapley3(game)


def gate_openings(rounds):
    """Rounds on which every seat of the subset awards 10/10."""
    return OrderedDict((s, sum(all(v[m].score == 10 for m in s) for v in rounds.values()))
                       for s in subsets())


def seat_scores(rounds, seat):
    import numpy as np
    return np.array([v[seat].score for v in rounds.values()], dtype=float)


def qwk(a, b):
    """Quadratic-weighted kappa with population moments (equal to Lin's
    concordance correlation, as in Section 3)."""
    import numpy as np
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    cov = ((a - a.mean()) * (b - b.mean())).mean()
    return 2.0 * cov / (a.var() + b.var() + (a.mean() - b.mean()) ** 2)


def binary_agreement(ya, yb):
    """Cohen's kappa with Byrt's marginal bounds, Jaccard and Fisher p for two
    binary raters."""
    import numpy as np
    from scipy import stats
    ya = np.asarray(ya, dtype=int)
    yb = np.asarray(yb, dtype=int)
    n = len(ya)
    n11 = int(((ya == 1) & (yb == 1)).sum())
    n10 = int(((ya == 1) & (yb == 0)).sum())
    n01 = int(((ya == 0) & (yb == 1)).sum())
    n00 = int(((ya == 0) & (yb == 0)).sum())
    pa, pb = ya.mean(), yb.mean()
    ao = (n11 + n00) / float(n)
    ae = pa * pb + (1 - pa) * (1 - pb)
    kappa = (ao - ae) / (1 - ae)
    kmax = (1 - abs(pa - pb) - ae) / (1 - ae)
    kmin = (max(0.0, pa + pb - 1) + max(0.0, 1 - pa - pb) - ae) / (1 - ae)
    union = n11 + n10 + n01
    return {"table": (n11, n10, n01, n00), "ao": ao, "kappa": kappa, "kmin": kmin,
            "kmax": kmax, "jaccard": (n11 / float(union)) if union else 0.0,
            "fisher_p": float(stats.fisher_exact([[n11, n10], [n01, n00]]).pvalue)}


def triplet_summary(seats):
    """Per-round council totals used by the anchoring and regression panels."""
    return {
        "mean": sum(seats[m].score for m in SEATS) / 3.0,
        "min": min(seats[m].score for m in SEATS),
        "any10": any(seats[m].score == 10 for m in SEATS),
        "crit": sum(seats[m].crit for m in SEATS),
        "major": sum(seats[m].major for m in SEATS),
        "minor": sum(seats[m].minor for m in SEATS),
        "imp": sum(seats[m].imp for m in SEATS),
    }


def early_round_contrast(corpus, max_round=4):
    """Round-matched early contrast (Section 6): blind-cohort triplets with
    r <= max_round against all pre-blind triplets (all of which have r <= 4)."""
    blind = [v for k, v in corpus.blind.items() if k[2] <= max_round]
    pre = list(corpus.preblind.values())
    assert max(k[2] for k in corpus.preblind) <= max_round
    out = {}
    for name, rows in (("blind", blind), ("preblind", pre)):
        t = [triplet_summary(v) for v in rows]
        out[name] = {
            "n": len(t),
            "any10": sum(x["any10"] for x in t),
            "defects": [x["crit"] + x["major"] + x["minor"] for x in t],
            "cm": [x["crit"] + x["major"] for x in t],
            "mean": [x["mean"] for x in t],
        }
    return out


def slice_triplets(corpus, slice_key):
    """Complete-triplet keys of one slice, in round order."""
    return sorted((k for k in corpus.complete if (k[0], k[1]) == slice_key), key=lambda k: k[2])


def multi_round_slices(corpus):
    return [s for s in corpus.slices() if s != CONTROL_SLICE]


def quintile_rows(corpus):
    """Complete triplets of the 12 multi-round slices with their normalized
    progress quintile q = min(floor(5 tau), 4), tau = k / (R_s - 1)."""
    rows = []
    for s in multi_round_slices(corpus):
        keys = slice_triplets(corpus, s)
        r_s = len(keys)
        for i, k in enumerate(keys):
            q = min(int(i / (r_s - 1) * 5), 4)
            t = triplet_summary(corpus.complete[k])
            rows.append({"slice": s, "key": k, "q": q, "mean": t["mean"], "min": t["min"]})
    return rows


TRANSITION_EVENTS = (
    ("mean_drop", "Triplet mean score drop"),
    ("min_drop", "Triplet min score drop"),
    ("drop999", "Drop from \u22659/9/9 to <9/9/9"),
    ("new_crit", "New Critical from Crit = 0"),
    ("major_up", "Major count increase"),
    ("minor_up", "Minor count increase"),
    ("maj_or_min_up", "Any Major or Minor increase"),
    ("any_up", "Any Crit, Major or Minor increase"),
    ("net_up", "Net total defect increase"),
    ("sev_esc", "Worst severity tier escalation"),
)


def _tier(t):
    return 3 if t["crit"] else 2 if t["major"] else 1 if t["minor"] else 0


def adjacent_transitions(corpus):
    """Strict adjacent complete-triplet transitions r -> r+1 in the 12
    multi-round slices. Returns (n, events, conditional hits, conditional n)."""
    events = OrderedDict((k, 0) for k, _ in TRANSITION_EVENTS)
    hits, base = Counter(), Counter()
    n = 0
    for s in multi_round_slices(corpus):
        keys = slice_triplets(corpus, s)
        for ka, kb in zip(keys, keys[1:]):
            if kb[2] != ka[2] + 1:
                continue
            n += 1
            a = triplet_summary(corpus.complete[ka])
            b = triplet_summary(corpus.complete[kb])
            da = a["crit"] + a["major"] + a["minor"]
            db = b["crit"] + b["major"] + b["minor"]
            events["mean_drop"] += b["mean"] < a["mean"]
            events["min_drop"] += b["min"] < a["min"]
            events["drop999"] += a["min"] >= 9 and b["min"] < 9
            events["new_crit"] += a["crit"] == 0 and b["crit"] > 0
            events["major_up"] += b["major"] > a["major"]
            events["minor_up"] += b["minor"] > a["minor"]
            events["maj_or_min_up"] += b["major"] > a["major"] or b["minor"] > a["minor"]
            events["any_up"] += (b["crit"] > a["crit"] or b["major"] > a["major"]
                                 or b["minor"] > a["minor"])
            events["net_up"] += db > da
            events["sev_esc"] += _tier(b) > _tier(a)
            for name, cond, hit in (
                    ("min999", a["min"] >= 9, b["min"] < 9),
                    ("major", a["major"] == 0, b["major"] > 0),
                    ("cm", a["crit"] + a["major"] == 0, b["crit"] + b["major"] > 0),
                    ("crit", a["crit"] == 0, b["crit"] > 0)):
                if cond:
                    base[name] += 1
                    hits[name] += bool(hit)
    return n, events, hits, base


# ---------------------------------------------------------------------------
# Dispatch log (protocol strip). Read-only; filtered to the corpus lock.
# ---------------------------------------------------------------------------
def _est(y, mo, d, h, mi, s):
    import datetime as dt
    return dt.datetime(y, mo, d, h, mi, s, tzinfo=dt.timezone(dt.timedelta(hours=-5))).timestamp()


def dispatch_counts(path=None):
    """Dispatches launched at or before the corpus lock, split at the blind
    cutoff. Returns None when the dispatch log is not available."""
    import json
    if path is None:
        env = os.environ.get("P01_COUNCIL_TASKS")
        if env:
            path = Path(env)
        elif (PAPER_DIR / "evidence" / DISPATCH_NAME).is_file():
            path = PAPER_DIR / "evidence" / DISPATCH_NAME
        else:
            path = tsv_path().with_name(DISPATCH_NAME)
    path = Path(path)
    if not path.is_file():
        return None
    rows = json.loads(path.read_text(encoding="utf-8"))
    lock = _est(2026, 12, 8, 18, 58, 26)
    cutoff = _est(2026, 12, 7, 15, 37, 0)
    rows = sorted((r for r in rows if float(r["launchedAt"]) <= lock),
                  key=lambda r: float(r["launchedAt"]))
    keys = Counter((r["repo"], r["slice"], r["round"], r["seat"]) for r in rows)
    pre = [r for r in rows if float(r["launchedAt"]) < cutoff]
    # The transition begins with the first dispatch of the blind re-audit
    # control slice (tk1/power-bom-docs-blind R1, 14:58:45 EST).
    first_control = min(float(r["launchedAt"]) for r in rows
                        if (r["repo"], r["slice"]) == CONTROL_SLICE)
    return {
        "total": len(rows),
        "before_cutoff": len(pre),
        "after_cutoff": len(rows) - len(pre),
        "transitional": sum(float(r["launchedAt"]) >= first_control for r in pre),
        "unique": len(keys),
        "retries": sum(v - 1 for v in keys.values()),
        "raw_errors": sum(str(r.get("rawError")) not in ("None", "", "null") for r in rows),
    }


# ---------------------------------------------------------------------------
# Layout helpers. Every figure is laid out by hand in inches (origin at the
# lower-left corner) so that its size is exact and nothing is rescaled.
# ---------------------------------------------------------------------------
FS = tk.FONT_SIZES_PT["label"]        # 8 pt labels
FS_SMALL = tk.FONT_SIZES_PT["tick"]   # 7 pt ticks and annotations (the floor)
LW_DATA = tk.LINE_WIDTHS_PT["data"]
LW_AXIS = tk.LINE_WIDTHS_PT["axis"]
LW_LEADER = tk.LINE_WIDTHS_PT["leader"]


def new_figure(height, width="wide"):
    """A blank figure at a house width with manual layout.

    A no-op placeholder layout engine pins the manual layout: with no engine,
    matplotlib 3.11 re-reads figure.constrained_layout.use (True in the house
    rcParams) when the PDF canvas is swapped in, and the next save would then
    run constrained layout over hand-placed axes."""
    from matplotlib.layout_engine import PlaceHolderLayoutEngine
    fig, ax = tk.tk_figure(width, height=height, layout="none")
    ax.remove()
    fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True,
                                                  colorbar_gridspec=False))
    return fig


def axes_in(fig, left, bottom, width, height, **kw):
    """Axes at an exact position given in inches."""
    fw, fh = fig.get_size_inches()
    return fig.add_axes((left / fw, bottom / fh, width / fw, height / fh), **kw)


def canvas(fig, zorder=5):
    """Transparent full-figure axes in inch coordinates, for diagrams, panel
    letters and cross-panel annotation."""
    fw, fh = fig.get_size_inches()
    ax = axes_in(fig, 0.0, 0.0, fw, fh, zorder=zorder)
    ax.set_xlim(0.0, fw)
    ax.set_ylim(0.0, fh)
    ax.set_axis_off()
    # Structural strokes are solid unless a dash is asked for explicitly.
    ax.set_prop_cycle(color=[tk.SLATEDEEP], linestyle=["-"])
    return ax


def panel_letter(cv, x, y, letter):
    """Bold lowercase panel letter (house panel style) at inch position."""
    return cv.text(x, y, letter, ha="left", va="baseline", fontsize=tk.FONT_SIZES_PT["panel"],
                   fontweight="bold", color=tk.INK)


def finish_axes(ax, grid="y"):
    """House tick styling; grid on the given axis only (or none)."""
    ax.grid(False)
    if grid in ("x", "y", "both"):
        ax.grid(True, axis=grid)
    ax.tick_params(labelsize=FS_SMALL)
    return ax


def neutral_ramp(n_levels=7):
    """Seven monotonic sequential neutral levels sampled directly from the
    official house ``tk_neutral`` colormap in ``tk_plot_style.py``
    (t = 0.25..1.00, corresponding to stops #E4E8EE down to #2B313C;
    L* 91.9 down to 20.2, WCAG >= 4.91:1 against ink on scores 6-9 and white
    on scores 3-5, zero collision with Neon's cobalt score-10 hue)."""
    cmap = tk.tk_colormaps()["tk_neutral"]
    step = (1.0 - 0.25) / float(n_levels - 1) if n_levels > 1 else 0.0
    out = []
    for i in range(n_levels):
        r, g, b, _ = cmap(0.25 + i * step)
        out.append("#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255)))
    return out


def text_ink_on(fill):
    """Ink or white, whichever contrasts more with `fill`; asserts 4.5:1."""
    c_ink = tk.wcag_contrast(tk.INK, fill)
    c_white = tk.wcag_contrast("#FFFFFF", fill)
    colour, best = (tk.INK, c_ink) if c_ink >= c_white else ("#FFFFFF", c_white)
    assert best >= 4.5, (fill, best)
    return colour


def text(cv, x, y, s, size=None, color=None, ha="left", va="baseline", **kw):
    """Text on a canvas or axes (7 pt ink by default)."""
    return cv.text(x, y, s, fontsize=FS_SMALL if size is None else size,
                   color=tk.INK if color is None else color, ha=ha, va=va, **kw)


# Inter metrics (em): cap height = lining-figure height = 1490 / 2048; the
# dagger sits between 0.1905 and the cap height. matplotlib's "center" and
# "center_baseline" alignments centre the font's full ascender box, which puts
# capitals and digits about 0.8 pt (at 7 pt) below the intended centre line.
CAP_EM = 1490.0 / 2048.0
DAGGER_EM = (0.1905, CAP_EM)


def baseline_for(yc, size=None):
    """Baseline (inches) that centres cap height and digits on yc."""
    return yc - CAP_EM * (FS_SMALL if size is None else size) / 72.0 / 2.0


def text_mid(cv, x, yc, s, size=None, color=None, ha="left", **kw):
    """Text on an inch canvas with its cap height centred on yc."""
    return text(cv, x, baseline_for(yc, size), s, size=size, color=color, ha=ha,
                va="baseline", **kw)


def dagger(cv, x, yc, size=None, color=None):
    """A dagger whose ink is centred on (x, yc) inches."""
    size = FS if size is None else size
    mid = 0.5 * (DAGGER_EM[0] + DAGGER_EM[1]) * size / 72.0
    return text(cv, x, yc - mid, "\u2020", size=size, color=color, ha="center")


def _pdf_text_width_in(s, kw):
    """Exact horizontal advance width (inches) matching matplotlib's PDF backend.

    Using Agg's ``get_window_extent()`` at 72 dpi snaps glyph advances to hinted
    integer pixels, which drifts by up to ~2.7 pt from the unhinted TrueType
    advances written by ``backend_pdf.RendererPdf``. Measuring plain runs with
    ``FT2Font(..., LoadFlags.NO_HINTING)`` and mathtext runs with matplotlib's
    72-dpi ``mathtext_parser`` reproduces the vector PDF advances exactly.
    """
    from matplotlib.font_manager import findfont
    from matplotlib.ft2font import FT2Font, LoadFlags
    from matplotlib.text import Text
    from matplotlib.textpath import TextToPath

    probe_kw = {k: v for k, v in kw.items()
                if k in ("fontsize", "fontstyle", "style", "fontweight", "weight",
                         "fontfamily", "family", "fontproperties", "parse_math")}
    t = Text(0.0, 0.0, s, **probe_kw)
    clean_s, ismath = t._preprocess_math(s)
    prop = t.get_fontproperties()
    if ismath:
        parsed = TextToPath().mathtext_parser.parse(clean_s, 72, prop)
        return parsed.width / 72.0
    ft = FT2Font(findfont(prop))
    ft.set_size(prop.get_size_in_points(), 72)
    ft.set_text(clean_s, 0.0, flags=LoadFlags.NO_HINTING)
    return (ft.get_width_height()[0] / 64.0) / 72.0


def rich(cv, x, y, parts, ha="left", va="baseline", halo=None):
    """One line made of differently styled runs on an inch canvas.

    parts: [(string, text kwargs), ...]; each kwargs dict may also contain
    ``dy`` (vertical offset in inches for >= 7 pt sub/superscripts without
    mathtext shrinking below the 7 pt floor) and optional ``dx`` (extra
    horizontal kerning in inches before the run). Runs are set edge to edge
    using the exact unhinted PDF advance of each run, so include spaces in
    the strings."""
    runs, advances = [], []
    for s, kw in parts:
        kw = dict(kw)
        dx = kw.pop("dx", 0.0)
        dy = kw.pop("dy", 0.0)
        kw.setdefault("fontsize", FS_SMALL)
        kw.setdefault("color", tk.INK)
        t = cv.text(0.0, y + dy, s, ha="left", va=va, **kw)
        w = _pdf_text_width_in(s, kw)
        runs.append(t)
        advances.append((dx, w))
    total = sum(dx + w for dx, w in advances)
    xx = {"left": x, "center": x - total / 2.0, "right": x - total}[ha]
    x_spans = []
    for t, (dx, w) in zip(runs, advances):
        xx += dx
        t.set_x(xx)
        x_spans.append((xx, xx + w))
        xx += w
    if halo is not None and runs:
        from matplotlib.patches import Rectangle
        exts = [extent_in(t) for t in runs]
        pad = float(halo) if isinstance(halo, (int, float)) else 0.012
        bx0 = min(min(e[0] for e in exts), min(a for a, _ in x_spans)) - pad
        by0 = min(e[1] for e in exts) - pad
        bx1 = max(max(e[2] for e in exts), max(b for _, b in x_spans)) + pad
        by1 = max(e[3] for e in exts) + pad
        z = min(t.get_zorder() for t in runs)
        cv.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, facecolor="#FFFFFF",
                               edgecolor="none", linewidth=0.0, zorder=max(z - 0.5, 3.5)))
    return runs


def rich_mid(cv, x, yc, parts, ha="left", size=None, halo=None):
    """Multi-run line on an inch canvas with its base cap height centred on yc."""
    return rich(cv, x, baseline_for(yc, size), parts, ha=ha, va="baseline", halo=halo)


# ---------------------------------------------------------------------------
# Diagram primitives on an inch canvas (1 data unit = 1 inch on both axes).
# Strokes are orthogonal polylines with mitred corners; arrowheads are drawn
# as filled wedges so that their size is exact and independent of the path.
# ---------------------------------------------------------------------------
LW_STRUCT = 0.8                       # structural strokes in diagrams (pt)
HEAD_LEN, HEAD_HALF = 0.058, 0.025    # arrowhead length and half-width (in)


def rounded_box(cv, x, y, w, h, edge=None, lw=None, fill=None, radius=0.05, zorder=3):
    """Rounded rectangle with its lower-left corner at (x, y) inches."""
    from matplotlib.patches import FancyBboxPatch
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%g" % radius,
                           facecolor=tk.TK_PALETTE["tint"] if fill is None else fill,
                           edgecolor=tk.HAIR if edge is None else edge,
                           linewidth=LW_AXIS if lw is None else lw, zorder=zorder)
    cv.add_patch(patch)
    return patch


def arrowhead(cv, tip, direction, color=None, length=HEAD_LEN, half=HEAD_HALF, zorder=6):
    """Filled wedge with its tip at `tip`, pointing along `direction`."""
    from matplotlib.patches import Polygon
    dx, dy = direction
    norm = math.hypot(dx, dy)
    ux, uy = dx / norm, dy / norm
    bx, by = tip[0] - ux * length, tip[1] - uy * length
    wedge = Polygon([tip, (bx - uy * half, by + ux * half), (bx + uy * half, by - ux * half)],
                    closed=True, facecolor=tk.SLATEDEEP if color is None else color,
                    edgecolor="none", zorder=zorder)
    cv.add_patch(wedge)
    return wedge


def polyline(cv, pts, color=None, lw=None, head_end=False, head_start=False, zorder=6,
             linestyle="-"):
    """Orthogonal polyline through `pts` (inches) with optional arrowheads.

    The stroke stops just inside each arrowhead so that no line end shows
    beyond the wedge tip."""
    pts = [(float(a), float(b)) for a, b in pts]
    line = list(pts)
    color = tk.SLATEDEEP if color is None else color
    for flag, i, j in ((head_end, -1, -2), (head_start, 0, 1)):
        if not flag:
            continue
        (x1, y1), (x0, y0) = pts[i], pts[j]
        seg = math.hypot(x1 - x0, y1 - y0)
        assert seg > HEAD_LEN * 1.5, ("segment too short for an arrowhead", pts)
        ux, uy = (x1 - x0) / seg, (y1 - y0) / seg
        line[i] = (x1 - ux * HEAD_LEN * 0.8, y1 - uy * HEAD_LEN * 0.8)
        arrowhead(cv, (x1, y1), (ux, uy), color=color, zorder=zorder)
    xs, ys = zip(*line)
    cv.plot(xs, ys, color=color, lw=LW_STRUCT if lw is None else lw, linestyle=linestyle,
            solid_joinstyle="miter", solid_capstyle="butt", dash_capstyle="butt",
            zorder=zorder)


def junction(cv, x, y, color=None, size=3.2, zorder=7):
    """Filled dot marking a T-junction where one stroke splits or merges."""
    cv.plot([x], [y], linestyle="none", marker="o", markersize=size, markeredgewidth=0.0,
            color=tk.SLATEDEEP if color is None else color, zorder=zorder)


def text_width_in(cv, s, **kw):
    """Rendered width of a string in inches (the probe text is removed)."""
    kw.setdefault("fontsize", FS_SMALL)
    t = cv.text(0.0, 0.0, s, **kw)
    w = extent_in(t)
    t.remove()
    return w[2] - w[0]


def extent_in(artist):
    """Window extent of a drawn artist in figure inches (x0, y0, x1, y1)."""
    fig = artist.figure
    bb = artist.get_window_extent(fig.canvas.get_renderer())
    return (bb.x0 / fig.dpi, bb.y0 / fig.dpi, bb.x1 / fig.dpi, bb.y1 / fig.dpi)


def assert_inside(artists, box, pad=0.0, what="box"):
    """Assert that every artist lies inside box = (x0, y0, x1, y1) inches.

    pad is one inset for all sides or an (x, y) pair. Text extents span the
    full line height (ascender to descender), so a y pad of about 0.02 in
    already leaves the visible cap height well clear of a box edge."""
    x0, y0, x1, y1 = box
    px, py = (pad, pad) if not isinstance(pad, (tuple, list)) else pad
    for a in artists:
        ax0, ay0, ax1, ay1 = extent_in(a)
        if ax0 < x0 + px - 1e-3 or ax1 > x1 - px + 1e-3 or ay0 < y0 + py - 1e-3 \
                or ay1 > y1 - py + 1e-3:
            raise AssertionError("%r does not fit inside %s (%.3f..%.3f x %.3f..%.3f in)"
                                 % (a.get_text() if hasattr(a, "get_text") else a, what,
                                    ax0, ax1, ay0, ay1))


# ---------------------------------------------------------------------------
# Layout audit. Every figure is checked before it is saved: each drawn text
# must sit inside the page, be at least 7 pt, use a WCAG text ink, and not
# collide with another text. Collisions with marks are judged by eye.
# ---------------------------------------------------------------------------
TEXT_INKS = {tk.INK, tk.SLATEDEEP, tk.SLATE, tk.COBALT, tk.TK_PALETTE["amberdeep"].upper(),
             "#FFFFFF"}


def _drawn_texts(fig):
    import matplotlib.text as mtext
    from matplotlib.transforms import Bbox
    drawn = []
    orig = mtext.Text.draw

    def record(self, renderer):
        orig(self, renderer)
        if self.get_visible() and self.get_text().strip():
            bb = self.get_window_extent(renderer)
            s = self.get_text()
            # Replace Agg's 72-dpi hinted horizontal bbox with the exact
            # unhinted PDF advance for single-line horizontal runs so the
            # pre-save audit matches the saved vector PDF.
            if "\n" not in s and abs(self.get_rotation()) < 1e-6:
                px, _ = self.get_transform().transform(self.get_position())
                w_px = _pdf_text_width_in(s, {"fontproperties": self.get_fontproperties(),
                                              "parse_math": self.get_parse_math()}) * fig.dpi
                ha = self.get_horizontalalignment()
                if ha == "left":
                    x0, x1 = px, px + w_px
                elif ha == "right":
                    x0, x1 = px - w_px, px
                else:
                    x0, x1 = px - w_px / 2.0, px + w_px / 2.0
                bb = Bbox.from_extents(x0, bb.y0, x1, bb.y1)
            drawn.append((self, bb))

    mtext.Text.draw = record
    try:
        fig.canvas.draw()
    finally:
        mtext.Text.draw = orig
    seen, out = set(), []
    for t, bb in drawn:
        if id(t) not in seen:
            seen.add(id(t))
            out.append((t, bb))
    return out


def audit_text(fig, allow=(), tol_pt=0.6, white_ok=(), verbose=False):
    """Audit every drawn text of `fig`; raise AssertionError on any problem.

    allow:    (substring_a, substring_b) pairs whose boxes may touch.
    white_ok: substrings of texts that are white on a dark fill (checked
              separately with text_ink_on when they are drawn).
    Returns the minimum text margin to the page edge, in inches.
    """
    from matplotlib.colors import to_hex
    texts = _drawn_texts(fig)
    dpi = fig.dpi
    fw, fh = fig.get_size_inches()
    tol = tol_pt / 72.0 * dpi
    problems = []
    margin = float("inf")
    for t, bb in texts:
        s = t.get_text()
        margin = min(margin, bb.x0 / dpi, bb.y0 / dpi, fw - bb.x1 / dpi, fh - bb.y1 / dpi)
        if bb.x0 < -0.5 or bb.y0 < -0.5 or bb.x1 > fw * dpi + 0.5 or bb.y1 > fh * dpi + 0.5:
            problems.append("outside the page: %r" % s)
        if t.get_fontsize() < FS_SMALL - 1e-6:
            problems.append("below 7 pt (%.1f): %r" % (t.get_fontsize(), s))
        if "$" in s and ("_" in s or "^" in s) and t.get_fontsize() * 0.7 < FS_SMALL - 1e-6:
            problems.append("mathtext sub/superscript shrinks below 7 pt (base %.1f): %r"
                            % (t.get_fontsize(), s))
        colour = to_hex(t.get_color()).upper()
        if colour not in TEXT_INKS:
            problems.append("text ink %s is not a WCAG text token: %r" % (colour, s))
        if colour == "#FFFFFF" and not any(w in s for w in white_ok):
            problems.append("white text without a dark fill declared: %r" % s)
    for i in range(len(texts)):
        ti, bi = texts[i]
        for j in range(i + 1, len(texts)):
            tj, bj = texts[j]
            ox = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
            oy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if ox > tol and oy > tol:
                si, sj = ti.get_text(), tj.get_text()
                if any((a in si and b in sj) or (a in sj and b in si) for a, b in allow):
                    continue
                problems.append("texts overlap (%.1f x %.1f pt): %r / %r"
                                % (ox / dpi * 72, oy / dpi * 72, si, sj))
    if verbose:
        print("audit: %d texts, min page margin %.3f in" % (len(texts), margin))
    if problems:
        raise AssertionError("layout audit failed:\n  " + "\n  ".join(problems))
    return margin


def audit_pdf_spans(pdf_path, min_pt=6.95, allow_overlaps=()):
    """Measure every rendered glyph span in a saved PDF via PyMuPDF and assert:
    1. no visible glyph renders below the house 7 pt floor;
    2. no two distinct visible spans (or non-whitespace characters across spans)
       overlap on the same baseline orientation, catching any backend width drift.
    """
    import pymupdf
    doc = pymupdf.open(str(pdf_path))
    try:
        bad_size = []
        bad_overlap = []
        for page in doc:
            spans = []
            for block in page.get_text("rawdict")["blocks"]:
                for line in block.get("lines", []):
                    ldir = tuple(round(v, 3) for v in line.get("dir", (1.0, 0.0)))
                    for span in line.get("spans", []):
                        chars = [c for c in span.get("chars", []) if c["c"].strip()]
                        if not chars:
                            continue
                        txt = "".join(c["c"] for c in span.get("chars", []))
                        if span["size"] < min_pt:
                            bad_size.append("%.2f pt %s %r"
                                            % (span["size"], span["font"], txt))
                        # Tight bounding box over visible (non-whitespace) characters.
                        tb = (
                            min(c["bbox"][0] for c in chars),
                            min(c["bbox"][1] for c in chars),
                            max(c["bbox"][2] for c in chars),
                            max(c["bbox"][3] for c in chars),
                        )
                        spans.append((txt, tb, ldir, chars))
            for i in range(len(spans)):
                ti, bi, di, ci = spans[i]
                for j in range(i + 1, len(spans)):
                    tj, bj, dj, cj = spans[j]
                    if di != dj:
                        continue
                    ox = min(bi[2], bj[2]) - max(bi[0], bj[0])
                    oy = min(bi[3], bj[3]) - max(bi[1], bj[1])
                    if ox > 0.15 and oy > 1.0:
                        if any((a in ti and b in tj) or (a in tj and b in ti)
                               for a, b in allow_overlaps):
                            continue
                        bad_overlap.append("(%.2f x %.2f pt): %r / %r" % (ox, oy, ti, tj))
        errs = []
        if bad_size:
            errs.append("rendered spans below %.2f pt:\n  %s" % (min_pt, "\n  ".join(bad_size)))
        if bad_overlap:
            errs.append("overlapping rendered PDF spans:\n  %s" % "\n  ".join(bad_overlap))
        if errs:
            raise AssertionError("%s failed PDF span audit:\n%s"
                                 % (Path(pdf_path).name, "\n".join(errs)))
    finally:
        doc.close()

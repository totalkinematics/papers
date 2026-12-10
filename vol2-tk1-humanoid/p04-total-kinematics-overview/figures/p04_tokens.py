"""Number tokeniser shared by the Paper 04 figure checks and the provenance freezer.

It has no third-party imports so that ``freeze_provenance.py`` can use it
without loading matplotlib.

A *numeric token* is a run of digits (with optional decimal or thousands
separators and an optional ``a/b`` or ``a:b`` tail) that does not follow a
letter, a dot or a plus sign. Product, standard and part designations that
contain digits are names, not claims, and are removed first, as are git
hashes (7 to 40 hex characters with at least one letter).
"""
from __future__ import annotations

import re

GLOBAL_NAMES = (
    "OpenRB-150", "ATSAMD21G18", "SAMD21", "RP2040", "PCA9685", "Teensy 4.1",
    "Pi 4", "C++17", "C++20", "CRC-16", "VDI 2230", "ISO 2768-1", "ISO/TS 15066",
    "SO-101", "XL330", "MG90S", "MG996R", "Build123d", "TK1Face", "Swift 5",
    "Swift 6", "Q6", "J16", "J18", "L14", "W03", "6801", "S1", "S2", "S3", "S4",
    "S5", "S6", "R11", "R12", "R13", "R14", "R21", "R22", "R31", "R32", "R33",
    "-O0", "\u2212O0", "Three.js", "E2E", "UTF-8", "k-DOP", "\u00d8", "RFC 1952",
)
HASH_RE = re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*[0-9])[0-9a-f]{7,40}\b")
NUM_RE = re.compile(r"(?<![\w.+])\d+(?:[.,]\d+)*(?:[/:]\d+(?:[.,]\d+)*)?")
_VAL_RE = re.compile(r"(?<![\w.+])(\u2212|-)?(\d+(?:,\d{3})*(?:\.\d+)?)")


def strip_names(text: str, names=()) -> str:
    s = text.replace("\u2009", " ").replace("\u00a0", " ")
    for nm in sorted(set(GLOBAL_NAMES) | set(names), key=len, reverse=True):
        s = s.replace(nm, " ")
    return HASH_RE.sub(" ", s)


def tokens(text: str, names=()) -> list[str]:
    """Numeric tokens of ``text`` after names and hashes are removed."""
    return NUM_RE.findall(strip_names(text, names))


def values(text: str, names=()) -> list[float]:
    """Every number in ``text`` as a float, in order; a minus sign (U+2212 or
    an ASCII hyphen directly before the digits, not after a word) is kept.
    An en dash is a range separator, never a sign."""
    s = strip_names(text, names)
    out = []
    for m in _VAL_RE.finditer(s):
        sign, num = m.group(1), m.group(2).replace(",", "")
        start = m.start()
        if sign == "-" and start > 0 and (s[start - 1].isalnum() or s[start - 1] in ")]"):
            sign = None
        v = float(num)
        out.append(-v if sign else v)
    return out


def decimals(text: str, names=()) -> list[int]:
    """Number of decimals shown for every number in ``text``."""
    s = strip_names(text, names)
    return [len(m.group(2).split(".")[1]) if "." in m.group(2) else 0
            for m in _VAL_RE.finditer(s)]

#!/usr/bin/env python3
"""Strict BibTeX syntax, deduplication, field, and path-hygiene validator.

Validates `_design_system/master_references.bib` (and optionally companion `.md`
audit files) for the 16-paper Total Kinematics Technical Series.
"""

from __future__ import annotations

import os
import pathlib
import re
import sys
from difflib import SequenceMatcher

ALLOWED_TYPES = {
    "article",
    "book",
    "incollection",
    "inproceedings",
    "manual",
    "misc",
    "techreport",
}

STD_MONTHS = {
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
}

VENUE_FIELDS = {
    "journal",
    "booktitle",
    "publisher",
    "institution",
    "organization",
    "howpublished",
    "series",
}


def _leak_tokens() -> list[str]:
    tokens = [
        "/" + "Users" + "/",
        "/" + "home" + "/",
        "C:" + "\\" + "Users",
        "/" + "private" + "/" + "tmp",
    ]
    env_user = os.environ.get("USER", "").strip()
    if len(env_user) >= 3:
        tokens.append(env_user)
    return tokens


def check_path_leaks(path: pathlib.Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errs: list[str] = []
    for tok in _leak_tokens():
        if tok.lower() in text.lower():
            errs.append(f"{path.name}: forbidden workstation/user token detected")
    return errs


def _strip_math_and_urls(val: str) -> str:
    """Remove inline $...$ math and \\url{...} spans before checking bare '_', '%', '&'."""
    out: list[str] = []
    i = 0
    n = len(val)
    while i < n:
        if val.startswith(r"\url{", i):
            i += 5
            depth = 1
            while i < n and depth > 0:
                if val[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if val[i] == "{":
                    depth += 1
                elif val[i] == "}":
                    depth -= 1
                i += 1
            continue
        if val[i] == "$" and (i == 0 or val[i - 1] != "\\"):
            j = i + 1
            while j < n:
                if val[j] == "$" and val[j - 1] != "\\":
                    break
                j += 1
            if j >= n:
                return val  # leave unclosed $ to trigger math check
            i = j + 1
            continue
        out.append(val[i])
        i += 1
    return "".join(out)


def parse_and_validate_bib(bib_path: pathlib.Path) -> tuple[list[dict], list[str]]:
    text = bib_path.read_text(encoding="utf-8")
    errors: list[str] = []
    errors.extend(check_path_leaks(bib_path))

    # Pure 7-bit ASCII check guarantees 100% compatibility across BibTeX, natbib, and biber/biblatex.
    for lineno, line in enumerate(text.splitlines(), 1):
        for col, ch in enumerate(line, 1):
            if ord(ch) > 127:
                errors.append(
                    f"Line {lineno}:{col}: non-ASCII character U+{ord(ch):04X} ({ch!r}); "
                    "use braced LaTeX diacritics/punctuation for BibTeX compatibility"
                )

    entries: list[dict] = []
    i = 0
    n = len(text)

    def line_of(pos: int) -> int:
        return text.count("\n", 0, pos) + 1

    while i < n:
        # Skip whitespace and % comment lines outside entries
        if text[i].isspace():
            i += 1
            continue
        if text[i] == "%":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        if text[i] != "@":
            errors.append(f"Line {line_of(i)}: unexpected character {text[i]!r} outside entry")
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue

        start_pos = i
        start_line = line_of(i)
        m = re.match(r"@([A-Za-z]+)\s*\{\s*([A-Za-z0-9_:-]+)\s*,", text[i:])
        if not m:
            errors.append(f"Line {start_line}: malformed @entry header near {text[i:i+40]!r}")
            break

        etype = m.group(1).lower()
        key = m.group(2)
        if etype not in ALLOWED_TYPES:
            errors.append(f"Line {start_line} [{key}]: unsupported entry type @{etype}")

        i += m.end()
        fields: dict[str, str] = {}
        seen_fields: set[str] = set()

        while i < n:
            while i < n and text[i].isspace():
                i += 1
            if i < n and text[i] == "%":
                nl = text.find("\n", i)
                i = n if nl == -1 else nl + 1
                continue
            if i >= n:
                errors.append(f"Line {start_line} [{key}]: unclosed @entry at EOF")
                break
            if text[i] == "}":
                i += 1
                break

            fm = re.match(r"([A-Za-z][A-Za-z0-9_-]*)\s*=\s*", text[i:])
            if not fm:
                errors.append(
                    f"Line {line_of(i)} [{key}]: expected field assignment near {text[i:i+40]!r}"
                )
                break
            fname = fm.group(1)
            fname_low = fname.lower()
            if fname_low in seen_fields:
                errors.append(f"Line {line_of(i)} [{key}]: duplicate field '{fname}'")
            seen_fields.add(fname_low)
            i += fm.end()

            if i >= n:
                errors.append(f"Line {line_of(i)} [{key}.{fname}]: unexpected EOF")
                break

            if text[i] == "{":
                val_start = i + 1
                depth = 1
                i += 1
                while i < n and depth > 0:
                    if text[i] == "\\" and i + 1 < n:
                        i += 2
                        continue
                    if text[i] == "{":
                        depth += 1
                    elif text[i] == "}":
                        depth -= 1
                    i += 1
                if depth != 0:
                    errors.append(f"Line {line_of(val_start)} [{key}.{fname}]: unbalanced braces")
                    break
                fval = text[val_start : i - 1]
            elif text[i] == '"':
                errors.append(
                    f"Line {line_of(i)} [{key}.{fname}]: double-quoted field; standardize on braces {{...}}"
                )
                break
            else:
                bm = re.match(r"([A-Za-z0-9]+)", text[i:])
                if not bm:
                    errors.append(f"Line {line_of(i)} [{key}.{fname}]: invalid bareword value")
                    break
                bare = bm.group(1)
                if fname_low == "month" and bare.lower() not in STD_MONTHS:
                    errors.append(f"Line {line_of(i)} [{key}.month]: invalid month macro '{bare}'")
                elif fname_low != "month" and not bare.isdigit():
                    errors.append(
                        f"Line {line_of(i)} [{key}.{fname}]: unbraced non-numeric bareword '{bare}'"
                    )
                fval = bare
                i += bm.end()

            fields[fname_low] = fval

            while i < n and text[i].isspace():
                i += 1
            if i < n and text[i] == ",":
                i += 1
            elif i < n and text[i] == "}":
                continue
            else:
                errors.append(
                    f"Line {line_of(i)} [{key}.{fname}]: expected ',' or '}}' after field value"
                )
                break

        # Validate required fields & special characters
        if not (fields.get("author", "").strip() or fields.get("editor", "").strip()):
            errors.append(f"Line {start_line} [{key}]: missing required 'author' or 'editor'")
        if not fields.get("title", "").strip():
            errors.append(f"Line {start_line} [{key}]: missing required 'title'")
        year_val = fields.get("year", "").strip()
        if not re.fullmatch(r"(19|20)\d{2}", year_val):
            errors.append(f"Line {start_line} [{key}]: missing or invalid 4-digit 'year' ({year_val!r})")
        has_venue_or_url = any(fields.get(vf, "").strip() for vf in VENUE_FIELDS) or bool(
            fields.get("url", "").strip() or fields.get("doi", "").strip() or fields.get("eprint", "").strip()
        )
        if not has_venue_or_url:
            errors.append(f"Line {start_line} [{key}]: missing venue or persistent URL/DOI/eprint")

        for fk, fv in fields.items():
            if not fv.strip():
                errors.append(f"Line {start_line} [{key}.{fk}]: empty field value")
            if fk in ("url", "doi", "eprint"):
                continue
            # Check balanced $ math delimiters
            unescaped_dollars = len(re.findall(r"(?<!\\)\$", fv))
            if unescaped_dollars % 2 != 0:
                errors.append(f"Line {start_line} [{key}.{fk}]: unbalanced '$' math delimiter")
            cleaned = _strip_math_and_urls(fv)
            for bad_ch, label in [("%", "%"), ("&", "&"), ("_", "_")]:
                for m_bad in re.finditer(re.escape(bad_ch), cleaned):
                    pos = m_bad.start()
                    if pos == 0 or cleaned[pos - 1] != "\\":
                        errors.append(
                            f"Line {start_line} [{key}.{fk}]: unescaped bare '{label}' in {fv!r}"
                        )

        entries.append(
            {
                "type": etype,
                "key": key,
                "line": start_line,
                "fields": fields,
                "raw": text[start_pos:i],
            }
        )

    # Standard BibTeX .bst required fields per entry type
    req_by_type = {
        "article": ("author", "title", "journal", "year"),
        "inproceedings": ("author", "title", "booktitle", "year"),
        "incollection": ("author", "title", "booktitle", "publisher", "year"),
        "book": ("author", "title", "publisher", "year"),
        "techreport": ("author", "title", "institution", "year"),
        "manual": ("author", "title", "organization", "year"),
        "misc": ("author", "title", "year"),
    }
    for ent in entries:
        et = ent["type"]
        for rf in req_by_type.get(et, ()):
            if not ent["fields"].get(rf, "").strip():
                errors.append(f"Line {ent['line']} [{ent['key']}]: @{et} missing .bst field '{rf}'")

    # Case-insensitive duplicate key check
    seen_keys: dict[str, tuple[str, int]] = {}
    for ent in entries:
        k_low = ent["key"].lower()
        if k_low in seen_keys:
            prev_k, prev_line = seen_keys[k_low]
            errors.append(
                f"Duplicate citekey (case-insensitive): '{ent['key']}' (line {ent['line']}) "
                f"collides with '{prev_k}' (line {prev_line})"
            )
        else:
            seen_keys[k_low] = (ent["key"], ent["line"])

    # Semantic duplicate checks (DOI, eprint, and normalized title similarity)
    seen_dois: dict[str, str] = {}
    seen_eprints: dict[str, str] = {}
    norm_titles: list[tuple[str, str]] = []
    for ent in entries:
        key = ent["key"]
        doi = ent["fields"].get("doi", "").strip().lower()
        if doi:
            if doi in seen_dois:
                errors.append(
                    f"Duplicate DOI '{doi}' shared by '{seen_dois[doi]}' and '{key}'"
                )
            seen_dois[doi] = key
        ep = ent["fields"].get("eprint", "").strip().lower()
        if ep:
            if ep in seen_eprints:
                errors.append(
                    f"Duplicate arXiv eprint '{ep}' shared by '{seen_eprints[ep]}' and '{key}'"
                )
            seen_eprints[ep] = key
        raw_title = ent["fields"].get("title", "")
        nt = re.sub(r"[\s\{\}\\\"'`~,-]+", " ", raw_title).strip().lower()
        for prev_key, prev_nt in norm_titles:
            if nt == prev_nt:
                errors.append(
                    f"Exact title semantic duplicate between '{prev_key}' and '{key}'"
                )
            elif len(nt) > 25 and abs(len(nt) - len(prev_nt)) <= 0.19 * max(len(nt), len(prev_nt)):
                if SequenceMatcher(None, nt, prev_nt).ratio() > 0.90:
                    errors.append(
                        f"Near-identical title semantic duplicate between '{prev_key}' and '{key}'"
                    )
        norm_titles.append((key, nt))

    return entries, errors


def main(argv: list[str]) -> int:
    here = pathlib.Path(__file__).resolve().parent
    bib_path = pathlib.Path(argv[1]) if len(argv) > 1 else here / "master_references.bib"
    audit_path = here / "master_references_audit.md"

    entries, errors = parse_and_validate_bib(bib_path)
    if audit_path.exists():
        errors.extend(check_path_leaks(audit_path))
    errors.extend(check_path_leaks(pathlib.Path(__file__).resolve()))

    type_counts: dict[str, int] = {}
    for ent in entries:
        type_counts[ent["type"]] = type_counts.get(ent["type"], 0) + 1

    print(f"Validated file: {bib_path.name}")
    print(f"Total unique canonical entries: {len(entries)}")
    print(
        "Entry types: "
        + ", ".join(f"@{k}={v}" for k, v in sorted(type_counts.items()))
    )
    tk_self = [e["key"] for e in entries if re.fullmatch(r"tk2026p(0[1-9]|1[0-6])", e["key"])]
    print(f"Series self-citations (tk2026p01..tk2026p16): {len(tk_self)}/16")

    if len(tk_self) != 16:
        errors.append(f"Expected 16 series self-citations (tk2026p01..tk2026p16), found {len(tk_self)}")

    if errors:
        print(f"VALIDATION FAILED with {len(errors)} error(s):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("Duplicate keys (case-insensitive): 0")
    print("Semantic DOI / eprint / title duplicates: 0")
    print("Unbalanced braces or unescaped '%', '&', '_' outside URLs/DOIs: 0")
    print("Missing required fields (author/editor, title, year, venue/url): 0")
    print("Non-ASCII characters or workstation/user path leaks: 0")
    print("STATUS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

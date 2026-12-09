"""Read-only access to the robotics-builds repository at the commit the paper pins.

Every figure in this suite is generated from source files as they exist at commit
``177f532`` (full SHA below), never from the working tree, which has moved on since the
paper was written. Sources are read with ``git show <sha>:<path>`` and executed in
memory, so nothing is written into the repository (no checkout, no worktree, no
``__pycache__``).

Paths are resolved relative to this file so no absolute user path is baked into any
script, printed line, or output file. Override the repository location with the
``ROBOTICS_BUILDS_REPO`` environment variable if the layout differs.
"""

from __future__ import annotations

import os
import subprocess
import sys
import types
from pathlib import Path

PIN_SHA = "177f5321466af2eb2b7b1b5f2974819cef8ecad9"
PIN = PIN_SHA[:7]

SCRIPTS_DIR = Path(__file__).resolve().parent
FIGURES_DIR = SCRIPTS_DIR.parent
PAPER_DIR = FIGURES_DIR.parent
PAPERS_DIR = PAPER_DIR.parents[1]
DESIGN_SYSTEM_DIR = PAPERS_DIR / "_design_system"
REPO_DIR = Path(os.environ.get("ROBOTICS_BUILDS_REPO", PAPERS_DIR.parent / "robotics-builds"))

#: Absolute filesystem paths (the series leak pattern G3). No figure, script, output
#: file or manifest may contain a match.
LEAK_PATTERN = (r"""(^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/"""
                r"""|~/|[A-Za-z]:[\\/])""")


def git(*args: str) -> str:
    """Run a read-only git command against the robotics-builds repository."""
    allowed = {"show", "rev-list", "rev-parse", "ls-tree", "cat-file", "log"}
    if not args or args[0] not in allowed:
        raise ValueError(f"refusing non-read-only git command: {args[:1]}")
    result = subprocess.run(
        ["git", "-C", str(REPO_DIR), *args],
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )
    return result.stdout


def show(path: str, rev: str = PIN_SHA) -> str:
    """Return the text of ``path`` at ``rev`` (default: the pinned commit)."""
    return git("show", f"{rev}:{path}")


def load_module(path: str, name: str, rev: str = PIN_SHA) -> types.ModuleType:
    """Execute a stdlib-only repository module from ``rev`` in memory and return it."""
    source = show(path, rev)
    module = types.ModuleType(name)
    module.__file__ = f"robotics-builds@{rev[:7]}/{path}"
    sys.modules[name] = module  # dataclasses resolve annotations through sys.modules
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    return module


def repo_rel(path: str) -> str:
    """Provenance string for a repository file at the pinned commit."""
    return f"robotics-builds@{PIN}:{path}"


def paper_rel(path: Path) -> str:
    """Path of a paper file relative to the paper root (for manifests and logs)."""
    return path.resolve().relative_to(PAPER_DIR).as_posix()


def use_design_system() -> types.ModuleType:
    """Import the shared tk_plot_style module from the papers design system."""
    if str(DESIGN_SYSTEM_DIR) not in sys.path:
        sys.path.insert(0, str(DESIGN_SYSTEM_DIR))
    import tk_plot_style  # noqa: PLC0415

    return tk_plot_style

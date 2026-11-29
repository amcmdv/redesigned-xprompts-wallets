"""Apply the document marking to every documentation file (POL-001 clause 7, REQ-G02).

The marking text was decided by the owner on 2026-11-29 (OD-1). To change it, edit MARK/ORG and add
the old mark to LEGACY_MARKS, then run this tool: old banners are replaced in place.

    python tools/apply_marking.py          # add missing banners; idempotent
    python tools/apply_marking.py --check  # exit 1 if any documentation file is unmarked

Generated documents (the traceability matrix) get their banner from their generator, which imports BANNERS.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = "Research Demonstrator : Anthony Maregesi Chamba Muganda"
ORG = "MIT licence (see LICENSE)"
BANNERS = {
    ".md": f"> **{MARK}** · {ORG} · Not a production wallet.\n\n",
    ".feature": f"# {MARK} · {ORG} · Not a production wallet.\n",
}
# Earlier markings: a first line carrying one of these is replaced, not stacked on.
LEGACY_MARKS = ("DRAFT · UNDER REVIEW",)
# Directories that are not part of the repository's documentation set.
SKIPPED_PARTS = {"node_modules", "venv", "build", "dist"}


def documentation_files(root: Path = ROOT) -> list[Path]:
    out = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in BANNERS:
            continue
        parts = path.relative_to(root).parts
        hidden = any(part.startswith(".") and part != ".github" for part in parts)
        if hidden or SKIPPED_PARTS.intersection(parts) or any(part.endswith(".egg-info") for part in parts):
            continue
        out.append(path)
    return out


def is_marked(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    return bool(text) and MARK in text.splitlines()[0]


def mark(text: str, suffix: str) -> str:
    """Return text with the banner for this file type in front, unless it is already there."""
    first = text.splitlines()[0] if text else ""
    if MARK in first:
        return text
    if any(legacy in first for legacy in LEGACY_MARKS):
        rest = text.split("\n", 1)[1] if "\n" in text else ""
        return BANNERS[suffix].splitlines()[0] + "\n" + rest
    return BANNERS[suffix] + text


def main(argv: list[str]) -> int:
    unmarked = [p for p in documentation_files() if not is_marked(p)]
    if "--check" in argv:
        for path in unmarked:
            print("UNMARKED", path.relative_to(ROOT).as_posix())
        print("marking check:", "PASS" if not unmarked else "FAIL", f"({len(documentation_files())} files)")
        return 1 if unmarked else 0
    for path in unmarked:
        path.write_text(mark(path.read_text(encoding="utf-8"), path.suffix), encoding="utf-8")
        print("marked", path.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

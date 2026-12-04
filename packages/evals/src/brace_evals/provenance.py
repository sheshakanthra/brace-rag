"""Reproducibility stamps for eval reports (docs/06 §1.4).

The git SHA is read from ``.git/HEAD`` and the ref files directly: scripts never run git commands
(CLAUDE.md non-negotiable 5). Whether the working tree has uncommitted changes cannot be known
without git, so reports say "HEAD <sha> (working tree not checked)".
"""

import hashlib
from pathlib import Path

UNKNOWN = "unknown"


def git_head(root: Path) -> str:
    """Short SHA of HEAD, or ``uncommitted`` before the first commit, or ``unknown``."""
    git = root / ".git"
    head = git / "HEAD"
    if not head.is_file():
        return UNKNOWN
    content = head.read_text(encoding="utf-8").strip()
    if not content.startswith("ref:"):
        return content[:7]
    ref = content.split(":", 1)[1].strip()
    ref_file = git / ref
    if ref_file.is_file():
        return ref_file.read_text(encoding="utf-8").strip()[:7]
    packed = git / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1] == ref:
                return parts[0][:7]
    return "uncommitted"


def file_sha(path: Path, n: int = 12) -> str:
    """First ``n`` hex chars of a file's sha256 (``missing`` if absent)."""
    if not path.is_file():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:n]

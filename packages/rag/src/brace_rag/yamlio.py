"""Small YAML helpers shared by the corpus, registry and golden-set tooling.

Files are read with ``yaml.safe_load`` only. Writes keep key order and real Unicode (Tamil stays
readable in diffs) and are atomic, so an interrupted write never leaves a half-written manifest.
"""

from pathlib import Path

import yaml


class YamlFileError(ValueError):
    """A YAML file is missing or cannot be parsed."""


def read_yaml(path: Path) -> object:
    """Parse ``path`` with ``yaml.safe_load``.

    Raises ``YamlFileError`` (with the path in the message) if the file is missing or is not valid
    YAML.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise YamlFileError(f"{path}: file not found") from exc
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise YamlFileError(f"{path}: invalid YAML: {exc}") from exc


def dump_yaml(data: object) -> str:
    """Serialize ``data`` as block-style YAML, keeping key order and Unicode."""
    return yaml.safe_dump(
        data, sort_keys=False, allow_unicode=True, default_flow_style=False, width=110
    )


def write_text_atomic(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` via a temporary sibling file and an atomic replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    tmp.replace(path)


def write_yaml(path: Path, data: object, header: str = "") -> None:
    """Atomically write ``data`` to ``path``, preceded by an optional comment ``header``."""
    write_text_atomic(path, header + dump_yaml(data))

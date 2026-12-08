"""Versioned prompt files (``prompts/<name>.md``)."""

from dataclasses import dataclass, replace
from importlib.resources import files

import yaml


@dataclass(frozen=True, slots=True)
class Prompt:
    """A prompt file. Every call records its name and version."""

    name: str
    version: int
    text: str

    def fill(self, **values: str) -> "Prompt":
        """Replace each ``{{key}}``. Plain braces are left alone, so prompts can show JSON."""
        text = self.text
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        return replace(self, text=text)


def load_prompt(name: str) -> Prompt:
    """Read ``prompts/<name>.md``: YAML front matter with ``prompt_version``, then the text."""
    raw = files("brace_rag").joinpath(f"prompts/{name}.md").read_text("utf-8")
    _, front, text = raw.replace("\r\n", "\n").split("---\n", 2)
    return Prompt(name, int(yaml.safe_load(front)["prompt_version"]), text.strip())

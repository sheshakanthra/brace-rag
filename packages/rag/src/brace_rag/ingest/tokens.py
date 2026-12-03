"""Token counting for the chunker: the bge-m3 tokenizer (docs/05 §5), behind a plain callable so
tests can use a whitespace counter."""

from collections.abc import Callable
from functools import lru_cache

TokenCounter = Callable[[str], int]


def whitespace_counter(text: str) -> int:
    """Fallback/test counter: whitespace-separated words."""
    return len(text.split())


@lru_cache(maxsize=2)
def hf_counter(model: str = "BAAI/bge-m3") -> TokenCounter:
    """Token counter from the model's ``tokenizer.json`` (downloaded once into the Hugging Face
    cache; free, no account needed). Special tokens are not counted."""
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(hf_hub_download(model, "tokenizer.json"))

    def count(text: str) -> int:
        return len(tok.encode(text, add_special_tokens=False).ids)

    return count

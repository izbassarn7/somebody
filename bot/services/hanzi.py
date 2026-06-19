"""Character breakdown + etymology from the makemeahanzi dataset.

These are FACTUAL fields loaded from data, never generated. They are fed
into the enrichment prompt so the model only rephrases, not invents.
Download once: skishore/makemeahanzi/master/dictionary.txt
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CharInfo:
    char: str
    definition: str
    pinyin: list[str]
    decomposition: str            # Ideograph Description Sequence, e.g. ⿰女子
    radical: str
    etymology: str | None         # human-readable hint, or None


def _flatten_etymology(e: dict | None) -> str | None:
    if not e:
        return None
    parts = [e.get("hint")]
    if e.get("type") == "pictophonetic":
        if e.get("semantic"):
            parts.append(f"semantic {e['semantic']}")
        if e.get("phonetic"):
            parts.append(f"phonetic {e['phonetic']}")
    parts = [p for p in parts if p]
    return "; ".join(parts) or None


def load_chars(path: str | Path) -> dict[str, CharInfo]:
    """Parse dictionary.txt (one JSON object per line) into char -> CharInfo."""
    out: dict[str, CharInfo] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        out[d["character"]] = CharInfo(
            char=d["character"],
            definition=d.get("definition") or "",
            pinyin=d.get("pinyin") or [],
            decomposition=d.get("decomposition") or "",
            radical=d.get("radical") or "",
            etymology=_flatten_etymology(d.get("etymology")),
        )
    return out


def breakdown(word: str, chars: dict[str, CharInfo]) -> list[CharInfo]:
    """Per-character factual breakdown for a (possibly multi-char) word.

    Skips non-CJK characters and any char missing from the dataset.
    """
    return [chars[c] for c in word if c in chars]

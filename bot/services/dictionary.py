"""CC-CEDICT parser. Factual layer, loaded from data (never generated).

Line format:  Trad Simp [pin1 yin1] /def/def/
Comment lines start with '#'. Pinyin uses tone numbers 1-5 (5 = neutral)
and 'u:' for ü. Non-pinyin tokens (e.g. 'C', 'AA') are left untouched.
Download: CC-CEDICT dump (cedict_ts.u8) from mdbg, CC BY-SA.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_LINE = re.compile(r"^(\S+)\s+(\S+)\s+\[([^\]]*)\]\s+/(.+)/\s*$")
_SYLL = re.compile(r"^([a-zA-Zü:]+)([1-5])$")

_TONES = {
    "a": "aāáǎà", "e": "eēéěè", "i": "iīíǐì",
    "o": "oōóǒò", "u": "uūúǔù", "ü": "üǖǘǚǜ",
}


def _tone_syllable(tok: str) -> str:
    tok = tok.replace("u:", "ü").replace("U:", "Ü")
    m = _SYLL.match(tok)
    if not m:                       # not a toned pinyin syllable -> leave as is
        return tok.replace("ü", "ü")
    base, tone = m.group(1), int(m.group(2))
    if tone == 5:
        return base
    low = base.lower()
    if "a" in low:
        idx = low.index("a")
    elif "e" in low:
        idx = low.index("e")
    elif "ou" in low:
        idx = low.index("o")
    else:
        vowels = [i for i, c in enumerate(low) if c in "aeiouü"]
        if not vowels:
            return base
        idx = vowels[-1]
    ch = base[idx]
    marked = _TONES[ch.lower()][tone]
    return base[:idx] + (marked.upper() if ch.isupper() else marked) + base[idx + 1:]


def to_toned(numbered: str) -> str:
    """'ni3 hao3' -> 'nǐ hǎo'. Leaves non-pinyin tokens unchanged."""
    return " ".join(_tone_syllable(t) for t in numbered.split())


@dataclass(frozen=True)
class Entry:
    traditional: str
    simplified: str
    pinyin: str           # toned, e.g. 'nǐ hǎo'
    pinyin_numbered: str  # raw, e.g. 'ni3 hao3'
    definitions: list[str]


def parse_line(line: str) -> Entry | None:
    if not line or line.startswith("#"):
        return None
    m = _LINE.match(line.rstrip("\n"))
    if not m:
        return None
    trad, simp, py, defs = m.groups()
    return Entry(
        traditional=trad,
        simplified=simp,
        pinyin=to_toned(py),
        pinyin_numbered=py,
        definitions=[d for d in defs.split("/") if d],
    )


def load_dict(path: str | Path) -> dict[str, list[Entry]]:
    """simplified -> list of entries (a headword may have several readings)."""
    index: dict[str, list[Entry]] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        e = parse_line(line)
        if e:
            index.setdefault(e.simplified, []).append(e)
    return index

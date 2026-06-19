"""Pick level-appropriate example sentences from a Tatoeba zh-en dump.

Tatoeba gives real CC-licensed sentence pairs. We keep a pair only if the
Chinese side is short enough and almost all of its words are within the
learner's known HSK vocabulary, so examples stay readable at their level.

Download: tatoeba.org sentence pairs (cmn-eng), tab-delimited.
"""
from __future__ import annotations

from dataclasses import dataclass

import jieba


@dataclass(frozen=True)
class Example:
    zh: str
    en: str


def coverage(zh: str, known: set[str]) -> float:
    """Fraction of segmented words that are in the known vocabulary set."""
    words = [w for w in jieba.cut(zh) if w.strip() and not w.isascii()]
    if not words:
        return 0.0
    return sum(w in known for w in words) / len(words)


def is_appropriate(zh: str, known: set[str], *, max_chars: int = 14,
                   min_coverage: float = 0.8) -> bool:
    han = [c for c in zh if "\u4e00" <= c <= "\u9fff"]
    if not han or len(han) > max_chars:
        return False
    return coverage(zh, known) >= min_coverage


def pick_examples(pairs: list[Example], target: str, known: set[str],
                  *, limit: int = 2, **kw) -> list[Example]:
    """Examples that contain the target word and are level-appropriate,
    shortest first (shorter sentences are easier to learn from)."""
    hits = [p for p in pairs
            if target in p.zh and is_appropriate(p.zh, known, **kw)]
    hits.sort(key=lambda p: len(p.zh))
    return hits[:limit]

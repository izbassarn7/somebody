"""Pinyin for arbitrary Chinese text via pypinyin (for sentences, etc.).

For dictionary headwords prefer the CC-CEDICT pinyin (context-correct for
polyphones). Use this for free text where no CEDICT entry applies.
"""
from __future__ import annotations

from pypinyin import Style, pinyin as _pinyin


def to_pinyin(text: str) -> str:
    return " ".join(s[0] for s in _pinyin(text, style=Style.TONE))

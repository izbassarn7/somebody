"""In-memory Tatoeba sentence store, indexed by character.

Loads CC-licensed zh-en pairs once and indexes every example by the Chinese
characters it contains, so finding candidate sentences for a target word
touches only the small per-character bucket instead of scanning the whole
corpus. Factual layer: sentences come straight from Tatoeba, never generated.

Download: tatoeba.org sentence pairs (cmn-eng), tab-delimited.
"""

from __future__ import annotations

from pathlib import Path

from bot.services import sentences
from bot.services.sentences import Example


def _is_han(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def parse_pair(line: str) -> Example | None:
    """Parse one Tatoeba line into an Example.

    Tolerates both the 4-column pairs export (id, cmn, id, eng) and a bare
    2-column (cmn, eng) form: numeric id columns carry no letters and are
    skipped, the first Han-bearing field is the Chinese side, and the first
    letter-bearing non-Han field is the English side.
    """
    zh: str | None = None
    en: str | None = None
    for field in line.rstrip("\n").split("\t"):
        field = field.strip()
        if not field:
            continue
        if any(_is_han(c) for c in field):
            if zh is None:
                zh = field
        elif en is None and any(c.isalpha() for c in field):
            en = field
    if zh and en:
        return Example(zh=zh, en=en)
    return None


class SentenceStore:
    """All example pairs plus a ``char -> examples`` index for fast lookup."""

    def __init__(self, examples: list[Example]) -> None:
        self.examples = examples
        self._by_char: dict[str, list[Example]] = {}
        for ex in examples:
            for ch in {c for c in ex.zh if _is_han(c)}:
                self._by_char.setdefault(ch, []).append(ex)

    def candidates(self, target: str) -> list[Example]:
        """Examples that *could* contain ``target``.

        Returns the smallest per-character bucket among the target's
        characters. Any sentence containing the whole target must contain each
        of its characters, so this bucket is a superset of the true hits that
        ``pick_examples`` then filters precisely -- but far smaller than the
        full corpus.
        """
        chars = [c for c in target if _is_han(c)]
        if not chars:
            return []
        return min((self._by_char.get(c, []) for c in chars), key=len)

    def pick(self, target: str, known: set[str], **kw) -> list[Example]:
        """Level-appropriate examples for ``target``.

        Filtering and ranking are delegated to ``sentences.pick_examples``;
        we only narrow the search space first via :meth:`candidates`.
        """
        return sentences.pick_examples(self.candidates(target), target, known, **kw)


def load_store(path: str | Path) -> SentenceStore:
    """Load a Tatoeba tsv into a SentenceStore. A missing file yields an
    empty store so callers (e.g. the enrichment runner) still work."""
    p = Path(path)
    if not p.exists():
        return SentenceStore([])
    examples: list[Example] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        ex = parse_pair(line)
        if ex:
            examples.append(ex)
    return SentenceStore(examples)

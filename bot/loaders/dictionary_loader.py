"""Load CC-CEDICT into the ``words`` table, tagged with HSK level and rank.

Factual layer only: simplified/traditional/pinyin/meaning come straight from
CC-CEDICT (parsed by ``bot.services.dictionary``), HSK level from open word
lists, and frequency_rank from a frequency list. Nothing here is generated.

The loader is idempotent on ``Word.simplified``: re-running updates existing
rows in place instead of inserting duplicates, so the row count is stable.

CLI:  ``python -m bot.loaders.dictionary_loader``  (init_db, load, report).
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.db.models import Word
from bot.db.session import SessionFactory, init_db
from bot.services import dictionary


def _read_word_set(path: str | Path) -> set[str]:
    """First whitespace/comma-separated token of each non-comment line.

    Open HSK lists vary (bare word, or word + pinyin + gloss); we only need
    the simplified headword. Missing files yield an empty set.
    """
    p = Path(path)
    if not p.exists():
        return set()
    words: set[str] = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        token = line.replace(",", "\t").replace(" ", "\t").split("\t", 1)[0].strip()
        if token:
            words.add(token)
    return words


def _load_hsk_levels(paths: dict[int, str]) -> dict[str, int]:
    """simplified -> HSK level. Lower levels win if a word appears in several."""
    levels: dict[str, int] = {}
    for level in sorted(paths, reverse=True):  # write low levels last -> they win
        for word in _read_word_set(paths[level]):
            levels[word] = level
    return levels


def _load_freq_ranks(path: str | Path) -> dict[str, int]:
    """simplified -> 1-based rank from a most-frequent-first list.

    Optional: if the file is absent we return {} and every word keeps rank 0.
    We never invent ranks.
    """
    p = Path(path)
    if not p.exists():
        # TODO: wire up an open frequency list (e.g. SUBTLEX-CH / BCC) in
        # scripts/download_data.sh and config.freq_path; until then rank stays 0.
        return {}
    ranks: dict[str, int] = {}
    rank = 0
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        token = line.replace(",", "\t").replace(" ", "\t").split("\t", 1)[0].strip()
        if not token:
            continue
        rank += 1
        ranks.setdefault(token, rank)  # keep the best (lowest) rank per word
    return ranks


async def load_words(session: AsyncSession) -> int:
    """Upsert every CC-CEDICT headword into ``words``; return rows touched.

    Idempotent on ``simplified``: existing rows are updated in place. A headword
    with several readings uses its first entry. HSK level and frequency_rank are
    looked up from the configured lists; unmatched words stay 0.
    """
    index = dictionary.load_dict(settings.cedict_path)
    hsk_levels = _load_hsk_levels(settings.hsk_paths)
    freq_ranks = _load_freq_ranks(settings.freq_path)

    existing = {w.simplified: w for w in (await session.execute(select(Word))).scalars()}

    for simplified, entries in index.items():
        entry = entries[0]
        word = existing.get(simplified)
        if word is None:
            word = Word(simplified=simplified)
            session.add(word)
            existing[simplified] = word
        word.traditional = entry.traditional
        word.pinyin = entry.pinyin
        word.meaning = "; ".join(entry.definitions)
        word.hsk_level = hsk_levels.get(simplified, 0)
        word.frequency_rank = freq_ranks.get(simplified, 0)

    await session.commit()
    return len(index)


async def counts_by_level(session: AsyncSession) -> dict[int, int]:
    """HSK level -> number of words, for levels 0 (untagged) through 4."""
    rows = await session.execute(select(Word.hsk_level, func.count()).group_by(Word.hsk_level))
    counts = dict(rows.all())
    return {level: counts.get(level, 0) for level in range(5)}


async def _main() -> None:
    await init_db()
    async with SessionFactory() as session:
        total = await load_words(session)
        counts = await counts_by_level(session)
    print(f"Loaded {total} words.")
    for level in range(5):
        label = "untagged" if level == 0 else f"HSK {level}"
        print(f"  {label}: {counts[level]}")


if __name__ == "__main__":
    asyncio.run(_main())

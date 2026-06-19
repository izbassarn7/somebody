"""Loader tests: tiny inline CC-CEDICT + HSK fixtures, in-memory SQLite.

We never touch the real 8MB dump here; settings paths are monkeypatched to
point at small temp files.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.config import settings
from bot.db.models import Base, Word
from bot.loaders.dictionary_loader import counts_by_level, load_words

# Three headwords; 好 has two readings (only the first is used).
CEDICT = """\
# CC-CEDICT sample
你好 你好 [ni3 hao3] /hello/hi/
好 好 [hao3] /good/well/
好 好 [hao4] /to be fond of/to like/
朋友 朋友 [peng2 you5] /friend/
"""

HSK1 = "你好\n好\n"
HSK2 = "朋友 peng2you5 friend\n"  # extra columns must be ignored


@pytest.fixture
def fixtures(tmp_path, monkeypatch):
    cedict = tmp_path / "cedict.u8"
    cedict.write_text(CEDICT, encoding="utf-8")
    hsk1 = tmp_path / "hsk1.txt"
    hsk1.write_text(HSK1, encoding="utf-8")
    hsk2 = tmp_path / "hsk2.txt"
    hsk2.write_text(HSK2, encoding="utf-8")

    monkeypatch.setattr(settings, "cedict_path", str(cedict))
    monkeypatch.setattr(settings, "hsk1_path", str(hsk1))
    monkeypatch.setattr(settings, "hsk2_path", str(hsk2))
    # levels 3/4 and the freq list intentionally absent
    monkeypatch.setattr(settings, "hsk3_path", str(tmp_path / "missing3.txt"))
    monkeypatch.setattr(settings, "hsk4_path", str(tmp_path / "missing4.txt"))
    monkeypatch.setattr(settings, "freq_path", str(tmp_path / "missing_freq.txt"))
    return tmp_path


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


async def _count(session) -> int:
    return (await session.execute(select(func.count()).select_from(Word))).scalar_one()


@pytest.mark.asyncio
async def test_rows_created_and_fields(fixtures, session):
    total = await load_words(session)
    assert total == 3  # three distinct simplified headwords
    assert await _count(session) == 3

    word = (await session.execute(select(Word).where(Word.simplified == "你好"))).scalar_one()
    assert word.traditional == "你好"
    assert word.pinyin == "nǐ hǎo"  # toned, from the parser
    assert word.meaning == "hello; hi"  # "; ".join(definitions)

    # multi-reading headword uses its first entry only
    hao = (await session.execute(select(Word).where(Word.simplified == "好"))).scalar_one()
    assert hao.meaning == "good; well"


@pytest.mark.asyncio
async def test_hsk_levels_tagged(fixtures, session):
    await load_words(session)
    levels = {w.simplified: w.hsk_level for w in (await session.execute(select(Word))).scalars()}
    assert levels == {"你好": 1, "好": 1, "朋友": 2}


@pytest.mark.asyncio
async def test_frequency_rank_zero_without_list(fixtures, session):
    await load_words(session)
    ranks = [w.frequency_rank for w in (await session.execute(select(Word))).scalars()]
    assert ranks == [0, 0, 0]  # no freq file -> never invented


@pytest.mark.asyncio
async def test_idempotent_on_rerun(fixtures, session):
    await load_words(session)
    first = await _count(session)
    await load_words(session)
    assert await _count(session) == first  # running twice keeps the count

    # values are still correct (updated in place, not duplicated)
    word = (await session.execute(select(Word).where(Word.simplified == "朋友"))).scalar_one()
    assert word.meaning == "friend" and word.hsk_level == 2


@pytest.mark.asyncio
async def test_counts_by_level(fixtures, session):
    await load_words(session)
    counts = await counts_by_level(session)
    assert counts == {0: 0, 1: 2, 2: 1, 3: 0, 4: 0}

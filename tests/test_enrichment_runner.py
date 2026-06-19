"""Enrichment runner tests. The Anthropic client is faked (no network);
DB is in-memory SQLite.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.db.models import Base, Word, WordEnrichment
from bot.runners import enrichment_runner
from bot.services.hanzi import CharInfo
from bot.services.sentence_store import SentenceStore
from bot.services.sentences import Example

GOOD_JSON = (
    '{"mnemonic": "woman + child = good", "fun_fact": "It pictures a mother with her child."}'
)


class FakeMessages:
    """Stand-in for client.messages: returns queued replies (str) or raises
    queued exceptions, recording every call."""

    def __init__(self, replies):
        self._replies = list(replies)
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(content=[SimpleNamespace(text=reply)])


class FakeClient:
    def __init__(self, *replies):
        self.messages = FakeMessages(replies)


# Tiny factual inputs so we never load the real 2.5MB / corpus files.
CHARS = {
    "好": CharInfo(
        char="好",
        definition="good",
        pinyin=["hǎo"],
        decomposition="⿰女子",
        radical="女",
        etymology="woman 女 beside child 子",
    )
}
STORE = SentenceStore([Example("你好", "Hello.")])


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        # 好 and 你好 are both HSK 1, so 你好 is a "known" word and the example
        # 你好 passes the level filter.
        s.add_all(
            [
                Word(id=1, simplified="好", pinyin="hǎo", meaning="good", hsk_level=1),
                Word(id=2, simplified="你好", pinyin="nǐ hǎo", meaning="hello", hsk_level=1),
            ]
        )
        await s.commit()
        yield s
    await engine.dispose()


async def _word(session, simplified):
    return (await session.execute(select(Word).where(Word.simplified == simplified))).scalar_one()


@pytest.mark.asyncio
async def test_cache_hit_skips_api_call(session):
    word = await _word(session, "好")
    session.add(WordEnrichment(word_id=word.id, mnemonic="cached", fun_fact="cached fact"))
    await session.commit()

    client = FakeClient()  # no replies queued: any call would IndexError
    result = await enrichment_runner.ensure_enrichment(
        session, word, client=client, chars=CHARS, store=STORE
    )

    assert result.mnemonic == "cached"
    assert client.messages.calls == []  # cache hit -> no API call


@pytest.mark.asyncio
async def test_success_persists_fields_and_examples(session):
    word = await _word(session, "好")
    client = FakeClient(GOOD_JSON)

    result = await enrichment_runner.ensure_enrichment(
        session, word, client=client, chars=CHARS, store=STORE
    )

    assert len(client.messages.calls) == 1
    assert result.mnemonic == "woman + child = good"
    assert result.fun_fact.startswith("It pictures")
    assert json.loads(result.examples_json) == [{"zh": "你好", "en": "Hello."}]
    # the model was given the facts, not asked to recall them
    sent_prompt = client.messages.calls[0]["messages"][0]["content"]
    assert "hǎo" in sent_prompt and "good" in sent_prompt


@pytest.mark.asyncio
async def test_malformed_reply_retries_then_falls_back(session):
    word = await _word(session, "好")
    client = FakeClient("not json at all", "still not json")

    result = await enrichment_runner.ensure_enrichment(
        session, word, client=client, chars=CHARS, store=STORE
    )

    assert len(client.messages.calls) == 2  # initial try + one retry
    assert result.mnemonic == "" and result.fun_fact == ""  # safe fallback
    assert json.loads(result.examples_json) == [{"zh": "你好", "en": "Hello."}]  # examples kept


@pytest.mark.asyncio
async def test_retry_succeeds_on_second_attempt(session):
    word = await _word(session, "好")
    client = FakeClient("oops not json", GOOD_JSON)

    result = await enrichment_runner.ensure_enrichment(
        session, word, client=client, chars=CHARS, store=STORE
    )

    assert len(client.messages.calls) == 2
    assert result.mnemonic == "woman + child = good"


@pytest.mark.asyncio
async def test_batch_resumes_and_skips_cached(session):
    # 你好 is already enriched; only 好 should be generated.
    session.add(WordEnrichment(word_id=2, mnemonic="x", fun_fact="y"))
    await session.commit()

    client = FakeClient(GOOD_JSON)
    stats = await enrichment_runner.run_batch(
        session, client=client, chars=CHARS, store=STORE, delay=0.0
    )

    assert stats == {"generated": 1, "skipped": 1, "total": 2}
    assert len(client.messages.calls) == 1

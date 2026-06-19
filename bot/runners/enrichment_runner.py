"""Enrichment runner: cache-or-generate the creative fields for a word.

Facts (pinyin, meaning, per-character breakdown, level-appropriate examples)
are gathered from data and fed into the prompt; the Anthropic model writes
ONLY the mnemonic and fun_fact (see services/enrichment.py). Each result is
cached in WordEnrichment, so a word is generated at most once.

Batch CLI:  python -m bot.runners.enrichment_runner
  pre-generates enrichment for every HSK 1-4 word, skipping already-cached
  rows (resume) and pausing between API calls (simple rate limit).
"""

from __future__ import annotations

import asyncio
import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.db.models import Word, WordEnrichment
from bot.db.session import SessionFactory, init_db
from bot.services import enrichment, hanzi
from bot.services.hanzi import CharInfo
from bot.services.sentence_store import SentenceStore, load_store

# Loaded once and reused: makemeahanzi breakdown data and the Tatoeba store.
_chars: dict[str, CharInfo] | None = None
_store: SentenceStore | None = None


def _get_chars() -> dict[str, CharInfo]:
    global _chars
    if _chars is None:
        _chars = hanzi.load_chars(settings.mmah_path)
    return _chars


def _get_store() -> SentenceStore:
    global _store
    if _store is None:
        _store = load_store(settings.tatoeba_path)
    return _store


def _make_client():
    from anthropic import AsyncAnthropic

    return AsyncAnthropic(api_key=settings.anthropic_api_key)


def _char_line(ci: CharInfo) -> str:
    """A single factual breakdown line for one character."""
    pinyin = "/".join(ci.pinyin) if ci.pinyin else "?"
    line = f"{ci.char} ({pinyin}): {ci.definition or '?'}"
    if ci.decomposition:
        line += f"; composed of {ci.decomposition}"
    if ci.etymology:
        line += f"; etymology: {ci.etymology}"
    return line


async def _known_words(session: AsyncSession, word: Word) -> set[str]:
    """Cumulative HSK vocabulary a learner at this word's level knows.

    Every word tagged at the word's level or below counts as known, so example
    sentences stay readable. Untagged words (level 0) fall back to the full
    HSK 1-4 set so examples can still be found.
    """
    level = word.hsk_level if word.hsk_level else 4
    rows = await session.execute(
        select(Word.simplified).where(Word.hsk_level > 0, Word.hsk_level <= level)
    )
    return set(rows.scalars())


async def _call_model(client, prompt: str, max_tokens: int) -> str:
    resp = await client.messages.create(
        model=settings.enrich_model,
        max_tokens=max_tokens,
        system=enrichment.SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text


async def ensure_enrichment(
    session: AsyncSession,
    word: Word,
    *,
    client=None,
    chars: dict[str, CharInfo] | None = None,
    store: SentenceStore | None = None,
    max_tokens: int = 400,
) -> WordEnrichment:
    """Return the cached WordEnrichment for ``word`` or generate and persist it.

    Facts come from data; the model only writes mnemonic + fun_fact. On an API
    or JSON/validation error we retry once, then fall back to empty creative
    fields while still keeping the gathered example sentences.
    """
    cached = await session.get(WordEnrichment, word.id)
    if cached is not None:
        return cached

    chars = chars if chars is not None else _get_chars()
    store = store if store is not None else _get_store()
    client = client if client is not None else _make_client()

    breakdown_lines = [_char_line(ci) for ci in hanzi.breakdown(word.simplified, chars)]
    known = await _known_words(session, word)
    examples = store.pick(word.simplified, known)
    example_lines = [f"{e.zh} — {e.en}" for e in examples]
    examples_json = json.dumps([{"zh": e.zh, "en": e.en} for e in examples], ensure_ascii=False)

    prompt = enrichment.build_prompt(
        word=word.simplified,
        pinyin=word.pinyin,
        meaning=word.meaning,
        breakdown_lines=breakdown_lines,
        example_lines=example_lines,
    )

    mnemonic, fun_fact = "", ""
    for attempt in range(2):  # initial try + one retry
        try:
            parsed = enrichment.parse_response(await _call_model(client, prompt, max_tokens))
            mnemonic, fun_fact = parsed.mnemonic, parsed.fun_fact
            break
        except Exception:
            if attempt == 1:  # retry exhausted -> safe fallback, examples kept
                mnemonic, fun_fact = "", ""

    row = WordEnrichment(
        word_id=word.id,
        mnemonic=mnemonic,
        fun_fact=fun_fact,
        examples_json=examples_json,
    )
    session.add(row)
    await session.commit()
    return row


async def run_batch(
    session: AsyncSession,
    *,
    client,
    chars: dict[str, CharInfo] | None = None,
    store: SentenceStore | None = None,
    delay: float = 0.0,
) -> dict[str, int]:
    """Pre-generate enrichment for every HSK 1-4 word.

    Skips words that already have a cached row (resume) and sleeps ``delay``
    seconds after each word that actually hit the API (simple rate limit).
    """
    words = (
        (
            await session.execute(
                select(Word)
                .where(Word.hsk_level >= 1, Word.hsk_level <= 4)
                .order_by(Word.hsk_level, Word.frequency_rank, Word.id)
            )
        )
        .scalars()
        .all()
    )

    generated = skipped = 0
    for word in words:
        if await session.get(WordEnrichment, word.id) is not None:
            skipped += 1
            continue
        await ensure_enrichment(session, word, client=client, chars=chars, store=store)
        generated += 1
        if delay:
            await asyncio.sleep(delay)

    return {"generated": generated, "skipped": skipped, "total": len(words)}


async def _main() -> None:
    await init_db()
    chars, store, client = _get_chars(), _get_store(), _make_client()
    async with SessionFactory() as session:
        stats = await run_batch(
            session,
            client=client,
            chars=chars,
            store=store,
            delay=settings.enrich_rate_delay,
        )
    print(
        f"Enrichment done: {stats['generated']} generated, "
        f"{stats['skipped']} already cached, "
        f"{stats['total']} HSK 1-4 words total."
    )


if __name__ == "__main__":
    asyncio.run(_main())

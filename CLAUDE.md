# HSK Learning Bot

Telegram bot for learning Chinese up to HSK 3-4: dictionary lookup,
pinyin, audio pronunciation, leveled example sentences, daily word drip,
and spaced-repetition review. English UI.

## Language rule
All bot-facing text and all generated content (mnemonics, fun facts) are
in English.

## Stack
- Python 3.12, managed with uv
- aiogram 3.x (async Telegram framework)
- SQLAlchemy 2.0 async ORM + aiosqlite
- pypinyin, jieba, edge-tts, anthropic (cheap model for enrichment)
- APScheduler for the drip job
- pytest + pytest-asyncio; ruff for lint/format

## Done and tested (do not reimplement)
bot/services/: srs.py, drip.py, dictionary.py, pinyin.py, hanzi.py,
sentences.py, enrichment.py. 40 tests under tests/.

## Core design rule
Facts (pinyin, meaning, character breakdown, etymology, examples) come
from data only. The model receives them as input and writes ONLY the
mnemonic and fun_fact. Never ask the model to recall Chinese facts.

## Conventions
- All bot I/O is async; no blocking calls in handlers.
- Logic lives in services/; handlers stay thin.
- Type hints everywhere. Run ruff check and ruff format before done.
- Secrets only via .env. Keep .env.example in sync.

## Testing
- Every new service/module gets pytest coverage.
- Mock the Anthropic call and edge-tts; never hit the network in tests.
- Use in-memory SQLite for DB tests.

## Workflow rules
- One feature per session, commit when green.
- When a design choice has tradeoffs, stop and ask before coding.
- Update this file when stack or structure changes.

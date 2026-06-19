# HSK Learning Bot

Telegram bot for learning Chinese up to HSK 3-4. English UI. Daily word
drip with mnemonics and real example sentences, all words flow into a
spaced-repetition (SM-2) review queue.

## Status

Tested and done (40 tests, `pytest`):
- `bot/services/srs.py` — SM-2 spaced repetition; new words first reviewed next day
- `bot/services/drip.py` — daily drip timing (quota, active window, interval)
- `bot/services/dictionary.py` — CC-CEDICT parser + tone-number to tone-mark (ni3 -> nǐ)
- `bot/services/pinyin.py` — pinyin for free text (pypinyin)
- `bot/services/hanzi.py` — character breakdown + etymology (makemeahanzi)
- `bot/services/sentences.py` — Tatoeba example filtering by HSK level (jieba)
- `bot/services/enrichment.py` — fact-grounded prompt + strict response schema

Skeleton, to complete in Claude Code (clearly marked in each file):
- `bot/db/models.py`, `bot/db/session.py` — shaped to match the services
- `bot/main.py` — starts bot + DB, /start handler
- handlers, enrichment runner (real model call), drip runner + scheduler

## Design

Facts are never generated. pinyin, meanings, character breakdown,
etymology and example sentences all come from data sources. The model
(a cheap one) receives those facts as input and only writes an English
mnemonic and rephrases the etymology into a friendly fun fact. This keeps
generation accurate and near-free, run once per word and cached.

## Setup

    uv sync --extra dev        # or: pip install -e ".[dev]" --break-system-packages
    ./scripts/download_data.sh # fetches makemeahanzi + CC-CEDICT
    # download Tatoeba pairs + an HSK 1-4 list manually (see the script output)
    pytest -q                  # 40 tests should pass
    cp .env.example .env       # add BOT_TOKEN and ANTHROPIC_API_KEY
    python -m bot.main

## Next steps (Claude Code sessions)

1. Data session: load CC-CEDICT into `words`, tag HSK levels, idempotent loader.
2. Enrichment runner: wrap `enrichment.build_prompt` / `parse_response`
   with a real Anthropic call, cache into `WordEnrichment`.
3. Handlers: /word lookup with edge-tts audio, review loop on
   again/hard/good/easy buttons over `srs`.
4. Drip runner: `run_tick()` per active user using `drip.due()`, picks an
   unseen word, ensures enrichment, sends it, creates an SRS card with
   `srs.new_card(today)`, updates state; APScheduler job every 5 min.

## Data sources & attribution

- CC-CEDICT — CC BY-SA. https://www.mdbg.net/chinese/dictionary?page=cc-cedict
- makemeahanzi — open source character data. https://github.com/skishore/makemeahanzi
- Tatoeba — CC BY / CC0 sentence pairs. https://tatoeba.org

Data files are gitignored; keep attribution if you publish.

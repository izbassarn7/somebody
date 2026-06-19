"""Enrichment prompt + response schema.

Design: all FACTS (pinyin, gloss, per-char breakdown, etymology, example
sentences) are gathered from data (CC-CEDICT, pypinyin, makemeahanzi,
Tatoeba) and passed INTO the prompt. The model does NOT recall facts; it
only writes an English mnemonic and rephrases the supplied etymology into
a friendly fun_fact. This keeps a cheap model accurate and near-free.
Generate once per word and cache in WordEnrichment.
"""
from __future__ import annotations

import json

from pydantic import BaseModel, Field, field_validator

SYSTEM = (
    "You are a concise Chinese teacher writing for an English-speaking "
    "learner. Use ONLY the facts provided. Do not invent pinyin, meanings, "
    "etymology, or examples. Reply with valid JSON only, no markdown."
)

# The model returns only the two creative fields; facts are already known.
PROMPT = """\
Facts about the word (authoritative, do not change):
- word: {word}
- pinyin: {pinyin}
- meaning: {meaning}
- character breakdown:
{breakdown}
- example sentences (already level-appropriate):
{examples}

Return JSON with exactly these keys:
  "mnemonic": one short English memory hook tying the characters to the
              meaning, max 25 words, grounded in the breakdown above.
  "fun_fact": one friendly English sentence rephrasing the etymology or a
              usage note from the facts above. No new claims.
"""


class Enrichment(BaseModel):
    mnemonic: str = Field(min_length=1, max_length=300)
    fun_fact: str = Field(min_length=1, max_length=400)

    @field_validator("mnemonic", "fun_fact")
    @classmethod
    def _no_blank(cls, v: str) -> str:
        return v.strip()


def build_prompt(*, word: str, pinyin: str, meaning: str,
                 breakdown_lines: list[str], example_lines: list[str]) -> str:
    return PROMPT.format(
        word=word, pinyin=pinyin, meaning=meaning,
        breakdown="\n".join(f"    {b}" for b in breakdown_lines) or "    (none)",
        examples="\n".join(f"    {e}" for e in example_lines) or "    (none)",
    )


def parse_response(text: str) -> Enrichment:
    """Parse the model's JSON reply, tolerating stray ```json fences."""
    clean = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return Enrichment.model_validate(json.loads(clean))

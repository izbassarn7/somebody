from pathlib import Path
import pytest
from bot.services.hanzi import load_chars, breakdown

DATA = Path("bot/data/mmah.txt")

@pytest.fixture(scope="module")
def chars():
    return load_chars(DATA)

def test_loads_thousands(chars):
    assert len(chars) > 5000

def test_known_char_fields(chars):
    hao = chars["好"]
    assert hao.decomposition == "⿰女子"
    assert hao.radical == "女"
    assert hao.etymology and "woman" in hao.etymology.lower()
    assert "hǎo" in hao.pinyin

def test_word_breakdown_multichar(chars):
    parts = breakdown("你好", chars)
    assert [c.char for c in parts] == ["你", "好"]
    assert all(c.etymology for c in parts)

def test_breakdown_skips_unknown(chars):
    # punctuation / latin chars are skipped, not crash
    parts = breakdown("好, ok", chars)
    assert [c.char for c in parts] == ["好"]

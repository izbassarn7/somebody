from pathlib import Path
import pytest
from bot.services.dictionary import to_toned, parse_line, load_dict

DATA = Path("bot/data/cedict.u8")

def test_tone_conversion_basics():
    assert to_toned("ni3 hao3") == "nǐ hǎo"
    assert to_toned("hao3") == "hǎo"
    assert to_toned("jiu3") == "jiǔ"      # last vowel
    assert to_toned("gui4") == "guì"      # ui -> i
    assert to_toned("lu:4") == "lǜ"       # u: -> ü
    assert to_toned("ma5") == "ma"        # neutral, no mark

def test_non_pinyin_tokens_preserved():
    assert to_toned("A A zhi4") == "A A zhì"

def test_parse_skips_comments():
    assert parse_line("# CC-CEDICT") is None
    assert parse_line("") is None

def test_parse_entry():
    e = parse_line("你好 你好 [ni3 hao3] /hello/hi/")
    assert e.simplified == "你好" and e.pinyin == "nǐ hǎo"
    assert "hello" in e.definitions

@pytest.fixture(scope="module")
def d():
    return load_dict(DATA)

def test_loads_many(d):
    assert len(d) > 50000

def test_lookup_real_word(d):
    entries = d["好"]
    assert any("hǎo" in e.pinyin for e in entries)
    assert any(any("good" in g for g in e.definitions) for e in entries)

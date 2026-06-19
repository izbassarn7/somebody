import pytest
from bot.services.enrichment import build_prompt, parse_response, Enrichment

def test_prompt_injects_facts_not_asks_for_them():
    p = build_prompt(word="好", pinyin="hǎo", meaning="good",
                     breakdown_lines=["女 = woman, 子 = son: a woman with a son"],
                     example_lines=["你好 — Hello."])
    assert "hǎo" in p and "woman with a son" in p
    # model must only produce the two creative keys
    assert '"mnemonic"' in p and '"fun_fact"' in p
    assert '"pinyin"' not in p.split("Return JSON")[1]

def test_parse_plain_json():
    e = parse_response('{"mnemonic":"woman + son = good","fun_fact":"It pictures a mother with her child."}')
    assert isinstance(e, Enrichment)
    assert e.mnemonic.startswith("woman")

def test_parse_with_code_fence():
    e = parse_response('```json\n{"mnemonic":"a","fun_fact":"b"}\n```')
    assert e.fun_fact == "b"

def test_rejects_missing_key():
    with pytest.raises(Exception):
        parse_response('{"mnemonic":"only one"}')

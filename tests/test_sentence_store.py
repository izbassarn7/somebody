from bot.services.sentence_store import SentenceStore, load_store, parse_pair
from bot.services.sentences import Example

KNOWN = {"我", "你", "好", "你好", "是", "老师", "他", "学生"}


def test_parse_two_column():
    e = parse_pair("你好\tHello.")
    assert e == Example(zh="你好", en="Hello.")


def test_parse_tatoeba_four_column():
    # id \t cmn \t id \t eng  (numeric id columns are skipped)
    e = parse_pair("123\t你好\t456\tHello.")
    assert e == Example(zh="你好", en="Hello.")


def test_parse_rejects_non_pair():
    assert parse_pair("") is None
    assert parse_pair("just english, no chinese") is None


def test_index_narrows_candidates():
    store = SentenceStore(
        [
            Example("你好", "Hello."),
            Example("他是学生", "He is a student."),
        ]
    )
    # candidates for 你 only come from the bucket that contains 你
    cands = store.candidates("你")
    assert Example("你好", "Hello.") in cands
    assert Example("他是学生", "He is a student.") not in cands


def test_pick_delegates_filtering():
    store = SentenceStore(
        [
            Example("你好", "Hello."),
            Example("他是学生", "He is a student."),
        ]
    )
    got = store.pick("你", KNOWN)
    assert [e.zh for e in got] == ["你好"]


def test_pick_no_match_is_empty():
    store = SentenceStore([Example("他是学生", "He is a student.")])
    assert store.pick("你", KNOWN) == []


def test_load_missing_file_is_empty(tmp_path):
    store = load_store(tmp_path / "nope.tsv")
    assert store.examples == []
    assert store.pick("你", KNOWN) == []


def test_load_from_file(tmp_path):
    tsv = tmp_path / "pairs.tsv"
    tsv.write_text("1\t你好\t2\tHello.\n3\t他是学生\t4\tHe is a student.\n", encoding="utf-8")
    store = load_store(tsv)
    assert len(store.examples) == 2
    assert [e.zh for e in store.pick("你", KNOWN)] == ["你好"]

from bot.services.sentences import Example, is_appropriate, pick_examples

# small HSK-1-ish known set
KNOWN = {"我", "你", "好", "你好", "是", "老师", "他", "她", "的", "很", "吗", "学生", "爱"}

def test_rejects_too_long():
    long_zh = "我" * 20
    assert not is_appropriate(long_zh, KNOWN, max_chars=14)

def test_rejects_unknown_heavy():
    # contains words outside the known set
    assert not is_appropriate("他在量子物理实验室工作", KNOWN)

def test_accepts_in_level():
    assert is_appropriate("你是老师吗", KNOWN)

def test_pick_prefers_shorter_and_contains_target():
    pairs = [
        Example("你是我的好老师，我很爱你", "You are my good teacher, I love you."),
        Example("你好", "Hello."),
        Example("他是学生", "He is a student."),  # no target 你
    ]
    got = pick_examples(pairs, "你", KNOWN, limit=2)
    assert all("你" in e.zh for e in got)
    assert got[0].zh == "你好"  # shortest first

def test_empty_when_no_match():
    pairs = [Example("他是学生", "He is a student.")]
    assert pick_examples(pairs, "你", KNOWN) == []

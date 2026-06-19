from bot.services.pinyin import to_pinyin

def test_basic():
    assert to_pinyin("你好") == "nǐ hǎo"

def test_sentence_spacing():
    assert to_pinyin("我是学生") == "wǒ shì xué shēng"

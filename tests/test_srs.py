from datetime import date, timedelta
from bot.services.srs import CardState, review, is_due, new_card, MIN_EASE, DEFAULT_EASE

T0 = date(2026, 6, 19)

def test_first_good_interval_is_1():
    s = review(CardState(), "good", T0)
    assert s.interval == 1 and s.repetitions == 1
    assert s.due == T0 + timedelta(days=1)

def test_second_good_interval_is_6():
    s = review(review(CardState(), "good", T0), "good", T0)
    assert s.interval == 6 and s.repetitions == 2

def test_third_good_scales_by_ease():
    s = CardState()
    for _ in range(3):
        s = review(s, "good", T0)
    assert s.interval == round(6 * s.ease)

def test_again_resets_repetitions():
    s = review(review(CardState(), "good", T0), "good", T0)
    s = review(s, "again", T0)
    assert s.repetitions == 0 and s.interval == 1

def test_easy_raises_ease_hard_lowers():
    assert review(CardState(), "easy", T0).ease > DEFAULT_EASE
    assert review(CardState(), "hard", T0).ease < DEFAULT_EASE

def test_ease_never_below_floor():
    s = CardState()
    for _ in range(20):
        s = review(s, "hard", T0)
    assert s.ease >= MIN_EASE

def test_is_due():
    assert is_due(CardState())  # never reviewed
    s = review(CardState(), "good", T0)
    assert not is_due(s, T0)
    assert is_due(s, T0 + timedelta(days=1))

def test_unknown_button_raises():
    import pytest
    with pytest.raises(ValueError):
        review(CardState(), "maybe", T0)


def test_new_card_not_due_same_day():
    c = new_card(T0)
    assert not is_due(c, T0)

def test_new_card_due_next_day():
    c = new_card(T0)
    assert is_due(c, T0 + timedelta(days=1))
    assert c.repetitions == 0 and c.ease == DEFAULT_EASE

def test_new_card_first_good_review_graduates():
    c = new_card(T0)
    s = review(c, "good", T0 + timedelta(days=1))
    assert s.interval == 1 and s.repetitions == 1

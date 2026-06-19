from datetime import datetime
from bot.services.drip import DripSettings, DripState, due

S = DripSettings(words_per_day=4, start_hour=9, end_hour=21)  # interval = 180 min

def at(h, m=0): return datetime(2026, 6, 19, h, m)

def test_outside_window_before():
    assert due(S, DripState(), at(8, 59)) is False

def test_outside_window_after():
    assert due(S, DripState(), at(21, 0)) is False

def test_first_of_day_inside_window():
    assert due(S, DripState(sent_today=0, last_sent=None), at(9, 0)) is True

def test_quota_reached():
    assert due(S, DripState(sent_today=4, last_sent=at(9)), at(15)) is False

def test_too_soon_after_last():
    assert due(S, DripState(sent_today=1, last_sent=at(9)), at(11, 0)) is False

def test_interval_elapsed():
    assert due(S, DripState(sent_today=1, last_sent=at(9)), at(12, 0)) is True

def test_zero_per_day_disables():
    assert due(DripSettings(words_per_day=0), DripState(), at(12)) is False

def test_invalid_window():
    assert due(DripSettings(words_per_day=3, start_hour=21, end_hour=9), DripState(), at(12)) is False

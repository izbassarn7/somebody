"""Daily word-drip scheduling. Pure decision logic, stdlib only.

A single scheduler tick calls `due()` for each active user. Timezone is
handled at the edge: pass `now` already converted to the user's local time.
The caller resets DripState (sent_today=0, last_sent=None) when the local
date rolls over.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DripSettings:
    words_per_day: int = 5
    start_hour: int = 9    # inclusive, local time
    end_hour: int = 21     # exclusive, local time


@dataclass(frozen=True)
class DripState:
    sent_today: int = 0
    last_sent: datetime | None = None  # naive, user-local


def _interval_minutes(s: DripSettings) -> float:
    window = (s.end_hour - s.start_hour) * 60
    return window / s.words_per_day


def due(settings: DripSettings, state: DripState, now: datetime) -> bool:
    """True if a new word should be sent to this user right now (local time)."""
    if settings.words_per_day <= 0 or settings.end_hour <= settings.start_hour:
        return False
    if not (settings.start_hour <= now.hour < settings.end_hour):
        return False
    if state.sent_today >= settings.words_per_day:
        return False
    if state.last_sent is None:
        return True
    elapsed_min = (now - state.last_sent).total_seconds() / 60
    return elapsed_min >= _interval_minutes(settings)

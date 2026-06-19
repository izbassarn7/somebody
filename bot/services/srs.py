"""Spaced repetition core (SM-2). Stdlib only, pure functions, easy to test."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta

MIN_EASE = 1.3
DEFAULT_EASE = 2.5


@dataclass(frozen=True)
class CardState:
    """Per-user, per-word review state. Persist these four fields in the DB."""
    ease: float = DEFAULT_EASE   # SM-2 ease factor
    interval: int = 0            # days until next review
    repetitions: int = 0         # consecutive successful recalls
    due: date | None = None      # next review date


# UX buttons -> SM-2 quality grade (0..5)
GRADE = {"again": 1, "hard": 3, "good": 4, "easy": 5}


def review(state: CardState, button: str, today: date | None = None) -> CardState:
    """Apply one review and return the new state. `button` is one of GRADE keys."""
    if button not in GRADE:
        raise ValueError(f"unknown button: {button!r}")
    q = GRADE[button]
    today = today or date.today()

    if q < 3:  # failed recall -> relearn from scratch
        reps, interval = 0, 1
    else:
        if state.repetitions == 0:
            interval = 1
        elif state.repetitions == 1:
            interval = 6
        else:
            interval = round(state.interval * state.ease)
        reps = state.repetitions + 1

    ease = state.ease + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    ease = max(MIN_EASE, ease)

    return replace(state, ease=round(ease, 4), interval=interval,
                   repetitions=reps, due=today + timedelta(days=interval))


def is_due(state: CardState, today: date | None = None) -> bool:
    today = today or date.today()
    return state.due is None or state.due <= today


def new_card(today: date | None = None) -> CardState:
    """A freshly introduced word (e.g. from the daily drip).

    First review is scheduled for the NEXT day, so a word is not pushed
    back into the review queue on the same day it was first shown.
    """
    today = today or date.today()
    return CardState(due=today + timedelta(days=1))

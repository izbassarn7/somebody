"""SQLAlchemy 2.0 models. SKELETON for the data/handler sessions in Claude Code.

Fields are shaped to match the tested service layer: Progress mirrors
srs.CardState; UserSettings/User mirror drip.DripSettings + DripState;
WordEnrichment caches the model output keyed by word.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)  # telegram user id
    timezone: Mapped[str] = mapped_column(default="Asia/Almaty")
    hsk_level: Mapped[int] = mapped_column(default=1)
    drip_enabled: Mapped[bool] = mapped_column(default=True)
    # drip.DripSettings
    words_per_day: Mapped[int] = mapped_column(default=5)
    start_hour: Mapped[int] = mapped_column(default=9)
    end_hour: Mapped[int] = mapped_column(default=21)
    # drip.DripState
    sent_today: Mapped[int] = mapped_column(default=0)
    last_sent: Mapped[datetime | None] = mapped_column(default=None)
    day_anchor: Mapped[date | None] = mapped_column(default=None)

    progress: Mapped[list["Progress"]] = relationship(back_populates="user")


class Word(Base):
    __tablename__ = "words"
    id: Mapped[int] = mapped_column(primary_key=True)
    simplified: Mapped[str] = mapped_column(String(32), index=True)
    traditional: Mapped[str] = mapped_column(String(32), default="")
    pinyin: Mapped[str] = mapped_column(String(128), default="")
    meaning: Mapped[str] = mapped_column(Text, default="")
    hsk_level: Mapped[int] = mapped_column(index=True, default=0)
    frequency_rank: Mapped[int] = mapped_column(default=0)


class WordEnrichment(Base):
    __tablename__ = "word_enrichment"
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id"), primary_key=True)
    mnemonic: Mapped[str] = mapped_column(Text, default="")
    fun_fact: Mapped[str] = mapped_column(Text, default="")
    examples_json: Mapped[str] = mapped_column(Text, default="[]")
    generated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class Progress(Base):
    """One row per (user, word). Mirrors srs.CardState."""
    __tablename__ = "progress"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id"), primary_key=True)
    ease: Mapped[float] = mapped_column(default=2.5)
    interval: Mapped[int] = mapped_column(default=0)
    repetitions: Mapped[int] = mapped_column(default=0)
    due: Mapped[date | None] = mapped_column(default=None, index=True)

    user: Mapped["User"] = relationship(back_populates="progress")

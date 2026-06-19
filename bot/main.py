"""Entrypoint. SKELETON: starts the bot and DB, registers /start.

The handler, enrichment-runner and drip-runner sessions in Claude Code
flesh this out (see README -> Next steps).
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

from bot.config import settings
from bot.db.session import init_db

dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Hi! I'm your HSK study bot. I'll send you new words daily with "
        "examples, and review them with you using spaced repetition.\n\n"
        "Commands (coming online): /word, /review, /drip, /setcount, /sethours"
    )


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    await init_db()
    bot = Bot(settings.bot_token)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

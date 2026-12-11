"""Start polling updates from Telegram."""

import asyncio
import logging

from aiogram import Bot, Dispatcher

from .cbr import CbrClient
from .config import BOT_TOKEN, DATABASE_PATH
from .handlers import setup_handlers
from .storage import UserSettings


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Заполните TELEGRAM_BOT_TOKEN в файле .env.")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = UserSettings(DATABASE_PATH)
    settings.initialize()

    bot = Bot(token=BOT_TOKEN)
    dispatcher = Dispatcher()
    dispatcher.include_router(setup_handlers(CbrClient(), settings))
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())


import asyncio
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
import database
from utils.logging import setup_logging, logger
from handlers import (
    start,
    sticker_packs,
    emoji_packs,
    upload,
    packs,
    settings as settings_handler,
    admin
)

async def main():
    setup_logging()
    logger.info("Starting Telegram Sticker & Custom Emoji Batch Manager Bot...")

    if not settings.BOT_TOKEN:
        logger.error("BOT_TOKEN environment variable is missing! Please set BOT_TOKEN in .env or environment.")
        sys.exit(1)

    # Initialize SQLite Database
    await database.init_db()

    # Initialize Bot & Dispatcher
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Include Routers
    dp.include_router(start.router)
    dp.include_router(sticker_packs.router)
    dp.include_router(emoji_packs.router)
    dp.include_router(upload.router)
    dp.include_router(packs.router)
    dp.include_router(settings_handler.router)
    dp.include_router(admin.router)

    # Automatically initialize admin IDs in DB if provided
    for admin_id in settings.admin_ids:
        await database.upsert_user(admin_id, is_admin=True)

    try:
        # Fetch Bot info
        bot_info = await bot.get_me()
        logger.info(f"Bot connected: @{bot_info.username} ({bot_info.id})")
        
        # Start Polling
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.critical(f"Bot encountered critical error: {e}", exc_info=True)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped by user.")

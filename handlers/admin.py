from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
import database
from handlers.start import check_auth

router = Router()

@router.message(Command("admin"))
async def cmd_admin_panel(message: Message):
    if not await check_auth(message):
        return

    text = (
        "👑 ADMIN PANEL\n\n"
        "Commands:\n"
        "• `/admin` - Show this panel\n"
        "• `/addadmin <user_id>` - Grant admin access to a user\n"
        "• `/stats` - View bot database statistics"
    )
    await message.answer(text, parse_mode="Markdown")

@router.message(Command("addadmin"))
async def cmd_add_admin(message: Message):
    if not await check_auth(message):
        return

    args = message.text.split()
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("Usage: `/addadmin <user_id>`", parse_mode="Markdown")
        return

    target_id = int(args[1])
    await database.upsert_user(target_id, is_admin=True)
    await message.answer(f"✅ User `{target_id}` is now an authorized admin.", parse_mode="Markdown")

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if not await check_auth(message):
        return

    # Gather stats
    import aiosqlite
    from config import settings

    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as c1:
            total_users = (await c1.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM packs") as c2:
            total_packs = (await c2.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM pack_items") as c3:
            total_items = (await c3.fetchone())[0]

    stats_text = (
        "📊 BOT STATISTICS\n\n"
        f"• Total Authorized Users: {total_users}\n"
        f"• Total Created Packs: {total_packs}\n"
        f"• Total Sticker/Emoji Items: {total_items}"
    )
    await message.answer(stats_text)

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database
from keyboards.main import get_main_keyboard, get_main_inline_keyboard
from utils.logging import logger

router = Router()

async def check_auth(event) -> bool:
    user = event.from_user
    if not user:
        return False
    is_admin = await database.is_user_admin(user.id)
    if not is_admin:
        unauth_text = "❌ You aren't authorized to use this bot."
        if isinstance(event, Message):
            await event.answer(unauth_text)
        elif isinstance(event, CallbackQuery):
            await event.answer(unauth_text, show_alert=True)
        return False
    return True

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    if not await check_auth(message):
        return
    
    await state.clear()
    await database.upsert_user(message.from_user.id, message.from_user.username)

    welcome_text = (
        "🎨 STICKER & EMOJI MANAGER\n\n"
        "Create Telegram sticker packs and custom emoji packs quickly.\n\n"
        "Choose what you want to create:"
    )
    await message.answer(welcome_text, reply_markup=get_main_keyboard())

@router.message(F.text == "❓ Help")
@router.message(Command("help"))
async def cmd_help(message: Message):
    if not await check_auth(message):
        return

    help_text = (
        "❓ HELP & GUIDE\n\n"
        "🎨 STICKER PACKS vs 😀 CUSTOM EMOJI PACKS\n"
        "• Sticker Packs: Regular stickers. Max side 512px.\n"
        "• Custom Emoji Packs: Telegram custom emoji. Canvas MUST BE EXACTLY 100x100px.\n\n"
        "📤 BATCH UPLOADING:\n"
        "1. Select '🎨 Sticker Pack' or '😀 Emoji Pack'\n"
        "2. Choose format (Static / Video / Animated)\n"
        "3. Enter pack title\n"
        "4. Send MANY files at once or one by one!\n"
        "5. The bot validates and auto-converts files\n"
        "6. Click '✅ FINISH' to review and create pack.\n\n"
        "⚙️ AUTOMATIC CONVERSION:\n"
        "• Images resized/padded to match exact Telegram specifications.\n"
        "• Videos converted to compliant VP9 WEBM format automatically."
    )
    await message.answer(help_text, reply_markup=get_main_keyboard())

@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext):
    if not await check_auth(callback):
        return
    await state.clear()
    await callback.message.edit_text(
        "🎨 STICKER & EMOJI MANAGER\n\nChoose what you want to create:",
        reply_markup=get_main_inline_keyboard()
    )
    await callback.answer()

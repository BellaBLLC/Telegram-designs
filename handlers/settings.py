from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database
from keyboards.common import get_settings_keyboard
from keyboards.main import get_main_keyboard
from utils.helpers import is_valid_emoji
from handlers.start import check_auth

router = Router()

class SettingsForm(StatesGroup):
    waiting_for_emoji = State()

@router.message(F.text == "⚙️ Settings")
@router.callback_query(F.data == "settings")
async def show_settings(event, state: FSMContext):
    if not await check_auth(event):
        return

    await state.clear()
    user_id = event.from_user.id
    user_info = await database.get_user(user_id) or {}

    default_emoji = user_info.get("default_emoji", "😀")
    auto_convert = bool(user_info.get("auto_convert", 1))

    text = (
        "⚙️ BOT SETTINGS\n\n"
        "Configure your default settings for sticker and custom emoji pack creation:\n\n"
        f"• Default Emoji Tag: {default_emoji}\n"
        f"• Auto-Convert / Resizing: {'Enabled' if auto_convert else 'Disabled'}"
    )

    kb = get_settings_keyboard(default_emoji, auto_convert)

    if isinstance(event, Message):
        await event.answer(text, reply_markup=kb)
    elif isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=kb)
        await event.answer()

@router.callback_query(F.data == "set_default_emoji")
async def start_set_default_emoji(callback: CallbackQuery, state: FSMContext):
    if not await check_auth(callback):
        return

    await state.set_state(SettingsForm.waiting_for_emoji)
    await callback.message.edit_text(
        "😀 SET DEFAULT EMOJI\n\n"
        "Send the emoji character you want to use as default tag when no caption emoji is provided:\n"
        "(e.g. 😀, ⭐, 🔥, ❤️)"
    )
    await callback.answer()

@router.message(SettingsForm.waiting_for_emoji)
async def process_new_default_emoji(message: Message, state: FSMContext):
    if not await check_auth(message):
        return

    emoji_text = message.text.strip()
    if not is_valid_emoji(emoji_text):
        await message.answer("❌ Invalid emoji. Please send a single valid emoji character (e.g. 😀):")
        return

    user_id = message.from_user.id
    await database.upsert_user(user_id, default_emoji=emoji_text)
    await state.clear()

    await message.answer(f"✅ Default emoji tag updated to '{emoji_text}'!", reply_markup=get_main_keyboard())

@router.callback_query(F.data == "toggle_auto_convert")
async def toggle_auto_convert(callback: CallbackQuery):
    if not await check_auth(callback):
        return

    user_id = callback.from_user.id
    user_info = await database.get_user(user_id) or {}
    current_setting = bool(user_info.get("auto_convert", 1))
    new_setting = not current_setting

    await database.upsert_user(user_id, auto_convert=new_setting)

    default_emoji = user_info.get("default_emoji", "😀")
    kb = get_settings_keyboard(default_emoji, new_setting)

    text = (
        "⚙️ BOT SETTINGS\n\n"
        "Configure your default settings for sticker and custom emoji pack creation:\n\n"
        f"• Default Emoji Tag: {default_emoji}\n"
        f"• Auto-Convert / Resizing: {'Enabled' if new_setting else 'Disabled'}"
    )

    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer(f"Auto-Convert {'Enabled' if new_setting else 'Disabled'}")

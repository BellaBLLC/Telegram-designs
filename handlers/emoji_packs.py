from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database
from keyboards.emoji import get_emoji_format_keyboard
from keyboards.stickers import get_upload_action_keyboard
from services.upload_manager import UploadManager
from utils.helpers import generate_short_name
from handlers.start import check_auth

router = Router()

class EmojiPackForm(StatesGroup):
    waiting_for_format = State()
    waiting_for_title = State()
    uploading_batch = State()

@router.message(F.text == "😀 Emoji Pack")
@router.message(F.text == "😀 CREATE EMOJI PACK")
@router.callback_query(F.data == "create_emoji")
async def start_emoji_pack_creation(event, state: FSMContext):
    if not await check_auth(event):
        return

    await state.clear()
    await state.set_state(EmojiPackForm.waiting_for_format)

    text = (
        "😀 CREATE CUSTOM EMOJI PACK\n\n"
        "You're creating a Telegram CUSTOM EMOJI PACK.\n"
        "Note: Custom emoji files must be strictly 100x100px canvas size (the bot will auto-resize/pad images if needed).\n\n"
        "Choose the format of custom emoji for this pack:"
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=get_emoji_format_keyboard())
    elif isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=get_emoji_format_keyboard())
        await event.answer()

@router.callback_query(EmojiPackForm.waiting_for_format, F.data.startswith("em_fmt_"))
async def select_emoji_format(callback: CallbackQuery, state: FSMContext):
    if not await check_auth(callback):
        return

    em_format = callback.data.replace("em_fmt_", "") # 'static', 'video', 'animated'
    await state.update_data(pack_type="emoji", pack_format=em_format)
    await state.set_state(EmojiPackForm.waiting_for_title)

    format_labels = {
        "static": "Static Custom Emoji (100x100 PNG/WEBP)",
        "video": "Video Custom Emoji (100x100 WEBM/MP4)",
        "animated": "Animated Custom Emoji (100x100 TGS Lottie)"
    }
    label = format_labels.get(em_format, em_format)

    text = (
        f"😀 CUSTOM EMOJI PACK ({label})\n\n"
        "Enter your custom emoji pack name/title:\n"
        "(e.g. My Cool Emojis)"
    )
    await callback.message.edit_text(text)
    await callback.answer()

@router.message(EmojiPackForm.waiting_for_title)
async def process_emoji_title(message: Message, state: FSMContext, bot):
    if not await check_auth(message):
        return

    title = message.text.strip()
    if not title or len(title) > 64:
        await message.answer("❌ Pack title must be between 1 and 64 characters. Please try again:")
        return

    data = await state.get_data()
    em_format = data.get("pack_format", "static")

    me = await bot.get_me()
    bot_username = me.username or "bot"

    short_name = generate_short_name(title, bot_username, is_emoji_pack=True)

    user_info = await database.get_user(message.from_user.id)
    default_emoji = user_info.get("default_emoji", "😀") if user_info else "😀"

    await UploadManager.start_session(
        user_id=message.from_user.id,
        pack_type="emoji",
        pack_format=em_format,
        title=title,
        short_name=short_name,
        default_emoji=default_emoji
    )

    await state.update_data(
        pack_title=title,
        short_name=short_name,
        default_emoji=default_emoji
    )
    await state.set_state(EmojiPackForm.uploading_batch)

    upload_prompt = (
        f"😀 CUSTOM EMOJI PACK: {title}\n"
        f"🏷️ Short Name: {short_name}\n"
        f"Format: {em_format.upper()}\n\n"
        "📤 Send your custom emoji files now!\n\n"
        "You can send MANY files one after another or as a batch.\n"
        "I will automatically validate and process each file.\n\n"
        "When you're finished, press '✅ FINISH'."
    )
    await message.answer(upload_prompt, reply_markup=get_upload_action_keyboard())

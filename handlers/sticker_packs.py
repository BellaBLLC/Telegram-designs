from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database
from keyboards.stickers import get_sticker_format_keyboard, get_upload_action_keyboard
from keyboards.main import get_main_keyboard
from services.upload_manager import UploadManager
from utils.helpers import generate_short_name
from handlers.start import check_auth

router = Router()

class StickerPackForm(StatesGroup):
    waiting_for_format = State()
    waiting_for_title = State()
    uploading_batch = State()

@router.message(F.text == "🎨 Sticker Pack")
@router.message(F.text == "🎨 CREATE STICKER PACK")
@router.callback_query(F.data == "create_sticker")
async def start_sticker_pack_creation(event, state: FSMContext):
    if not await check_auth(event):
        return

    await state.clear()
    await state.set_state(StickerPackForm.waiting_for_format)

    text = (
        "🎨 CREATE STICKER PACK\n\n"
        "You're creating a Telegram STICKER PACK.\n\n"
        "Choose the format of stickers for this pack:"
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=get_sticker_format_keyboard())
    elif isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=get_sticker_format_keyboard())
        await event.answer()

@router.callback_query(StickerPackForm.waiting_for_format, F.data.startswith("st_fmt_"))
async def select_sticker_format(callback: CallbackQuery, state: FSMContext):
    if not await check_auth(callback):
        return

    st_format = callback.data.replace("st_fmt_", "") # 'static', 'video', 'animated'
    await state.update_data(pack_type="sticker", pack_format=st_format)
    await state.set_state(StickerPackForm.waiting_for_title)

    format_labels = {
        "static": "Static Stickers (PNG / WEBP)",
        "video": "Video Stickers (WEBM / MP4 / GIF)",
        "animated": "Animated Stickers (TGS Lottie)"
    }
    label = format_labels.get(st_format, st_format)

    text = (
        f"🎨 STICKER PACK ({label})\n\n"
        "Enter your sticker pack name/title:\n"
        "(e.g. My Cool Stickers)"
    )
    await callback.message.edit_text(text)
    await callback.answer()

@router.message(StickerPackForm.waiting_for_title)
async def process_sticker_title(message: Message, state: FSMContext, bot):
    if not await check_auth(message):
        return

    title = message.text.strip()
    if not title or len(title) > 64:
        await message.answer("❌ Pack title must be between 1 and 64 characters. Please try again:")
        return

    data = await state.get_data()
    st_format = data.get("pack_format", "static")

    # Fetch bot username dynamically
    me = await bot.get_me()
    bot_username = me.username or "bot"

    # Generate short_name
    short_name = generate_short_name(title, bot_username, is_emoji_pack=False)

    # Get user settings for default emoji
    user_info = await database.get_user(message.from_user.id)
    default_emoji = user_info.get("default_emoji", "😀") if user_info else "😀"

    # Start Upload Session
    await UploadManager.start_session(
        user_id=message.from_user.id,
        pack_type="sticker",
        pack_format=st_format,
        title=title,
        short_name=short_name,
        default_emoji=default_emoji
    )

    await state.update_data(
        pack_title=title,
        short_name=short_name,
        default_emoji=default_emoji
    )
    await state.set_state(StickerPackForm.uploading_batch)

    upload_prompt = (
        f"🎨 STICKER PACK: {title}\n"
        f"🏷️ Short Name: {short_name}\n"
        f"Format: {st_format.upper()}\n\n"
        "📤 Send your sticker files now!\n\n"
        "You can send MANY files one after another or as a batch.\n"
        "I will automatically validate and process each file.\n\n"
        "When you're finished, press '✅ FINISH'."
    )
    await message.answer(upload_prompt, reply_markup=get_upload_action_keyboard())

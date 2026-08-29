import os
import uuid
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database
from config import settings
from services.upload_manager import UploadManager
from services.pack_manager import PackManager
from services.sticker_validator import StickerValidator
from services.emoji_validator import EmojiValidator
from keyboards.stickers import get_confirm_create_keyboard
from keyboards.main import get_main_keyboard
from utils.helpers import extract_emojis
from utils.logging import logger
from handlers.start import check_auth
from handlers.sticker_packs import StickerPackForm
from handlers.emoji_packs import EmojiPackForm

router = Router()

async def download_telegram_file(bot, file_id: str, dest_path: str) -> bool:
    try:
        tg_file = await bot.get_file(file_id)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        await bot.download_file(tg_file.file_path, destination=dest_path)
        return True
    except Exception as e:
        logger.error(f"Error downloading file {file_id}: {e}")
        return False

@router.message(F.text == "❌ CANCEL")
@router.message(F.text == "/cancel")
@router.callback_query(F.data == "cancel_upload")
async def cancel_batch_upload(event, state: FSMContext):
    if not await check_auth(event):
        return

    user_id = event.from_user.id
    await UploadManager.clear_session(user_id)
    await state.clear()

    cancel_msg = "❌ Upload session cancelled. Main menu:"
    if isinstance(event, Message):
        await event.answer(cancel_msg, reply_markup=get_main_keyboard())
    elif isinstance(event, CallbackQuery):
        await event.message.answer(cancel_msg, reply_markup=get_main_keyboard())
        await event.answer()

@router.message(F.text == "🗑️ REMOVE LAST")
async def remove_last_item(message: Message, state: FSMContext):
    if not await check_auth(message):
        return

    user_id = message.from_user.id
    session = await UploadManager.get_session(user_id)
    if not session or not session.get("items"):
        await message.answer("⚠️ No items in active session to remove.")
        return

    updated_session = await UploadManager.remove_item(user_id, len(session["items"]) - 1)
    new_count = len(updated_session.get("items", [])) if updated_session else 0
    await message.answer(f"🗑️ Last item removed. Remaining items: {new_count}")

@router.message(F.text == "👁️ PREVIEW")
async def preview_batch_upload(message: Message, state: FSMContext):
    if not await check_auth(message):
        return

    user_id = message.from_user.id
    session = await UploadManager.get_session(user_id)
    if not session or not session.get("items"):
        await message.answer("⚠️ Session is empty. Send some files first!")
        return

    pack_type = session["pack_type"].upper()
    count = len(session["items"])
    title = session["title"]
    
    text = (
        f"👁️ PACK PREVIEW\n\n"
        f"Type: {pack_type}\n"
        f"Title: {title}\n"
        f"Total Items: {count}\n\n"
        "Press '✅ FINISH' when you are ready to create the pack on Telegram."
    )
    await message.answer(text)

@router.message(F.text == "✅ FINISH")
@router.message(F.text == "/finish")
async def finish_batch_upload(message: Message, state: FSMContext):
    if not await check_auth(message):
        return

    user_id = message.from_user.id
    session = await UploadManager.get_session(user_id)
    if not session or not session.get("items"):
        await message.answer("⚠️ You haven't added any files yet! Send files first or press ❌ CANCEL.")
        return

    pack_type = session["pack_type"]
    count = len(session["items"])
    title = session["title"]

    summary_text = (
        f"📦 READY TO CREATE PACK\n\n"
        f"Type: {'🎨 Sticker Pack' if pack_type == 'sticker' else '😀 Custom Emoji Pack'}\n"
        f"Title: {title}\n"
        f"Items collected: {count}\n\n"
        "Click '🚀 CREATE PACK NOW' to finalize and publish to Telegram!"
    )
    await message.answer(summary_text, reply_markup=get_confirm_create_keyboard(pack_type))

@router.callback_query(F.data.startswith("confirm_create_"))
async def process_confirm_create(callback: CallbackQuery, state: FSMContext, bot):
    if not await check_auth(callback):
        return

    user_id = callback.from_user.id
    session = await UploadManager.get_session(user_id)
    if not session:
        await callback.answer("Session expired or not found.", show_alert=True)
        return

    await callback.message.edit_text("⏳ Processing files and creating pack on Telegram... Please wait...")

    success, result_msg, short_name = await PackManager.create_pack_from_session(user_id, bot)
    await state.clear()

    if success:
        success_text = (
            f"🎉 CONGRATULATIONS!\n\n"
            f"Your pack has been created on Telegram!\n\n"
            f"🔗 Link: {result_msg}\n\n"
            "Enjoy your new pack!"
        )
        await callback.message.answer(success_text, reply_markup=get_main_keyboard())
    else:
        error_text = f"❌ Failed to create pack:\n{result_msg}"
        await callback.message.answer(error_text, reply_markup=get_main_keyboard())

    await callback.answer()

@router.message(
    F.photo | F.document | F.sticker | F.video | F.animation,
    StickerPackForm.uploading_batch
)
@router.message(
    F.photo | F.document | F.sticker | F.video | F.animation,
    EmojiPackForm.uploading_batch
)
async def process_batch_file_upload(message: Message, state: FSMContext, bot):
    if not await check_auth(message):
        return

    user_id = message.from_user.id
    session = await UploadManager.get_session(user_id)
    if not session:
        await message.answer("⚠️ No active upload session. Please select '🎨 Sticker Pack' or '😀 Emoji Pack' from main menu.")
        return

    pack_type = session["pack_type"]     # 'sticker' or 'emoji'
    pack_format = session["pack_format"] # 'static', 'video', 'animated'
    default_emoji = session.get("default_emoji", "😀")

    # Extract emojis from message caption or user default
    caption_emojis = extract_emojis(message.caption, default=default_emoji)

    # Determine file_id and extension
    file_id = None
    file_name = f"file_{uuid.uuid4().hex}"

    if message.photo:
        file_id = message.photo[-1].file_id
        file_name += ".jpg"
    elif message.document:
        file_id = message.document.file_id
        file_name += "_" + (message.document.file_name or "doc.file")
    elif message.sticker:
        file_id = message.sticker.file_id
        file_name += ".webp" if not message.sticker.is_video else ".webm"
    elif message.video:
        file_id = message.video.file_id
        file_name += ".mp4"
    elif message.animation:
        file_id = message.animation.file_id
        file_name += ".mp4"

    if not file_id:
        await message.answer("❌ Unrecognized file format. Please send a valid image, video, document, or sticker.")
        return

    # Download file to local temp
    local_path = os.path.join(settings.TEMP_DIR, f"{user_id}_{file_name}")
    download_ok = await download_telegram_file(bot, file_id, local_path)

    if not download_ok:
        await message.answer("❌ Failed to download file from Telegram servers. Please try again.")
        return

    # Add to UploadManager
    item_data = {
        "file_id": file_id,
        "local_path": local_path,
        "emoji_list": caption_emojis,
        "original_name": file_name
    }

    updated_session = await UploadManager.add_item(user_id, item_data)
    total_count = len(updated_session.get("items", [])) if updated_session else 1

    await message.answer(f"✅ Added #{total_count} ({','.join(caption_emojis)}). Total: {total_count} files.\nSend more or press '✅ FINISH'.")

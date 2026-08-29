from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

def get_sticker_format_keyboard() -> InlineKeyboardMarkup:
    kb = [
        [InlineKeyboardButton(text="🖼️ Static (PNG/WEBP)", callback_data="st_fmt_static")],
        [InlineKeyboardButton(text="🎬 Video (WEBM/MP4/GIF)", callback_data="st_fmt_video")],
        [InlineKeyboardButton(text="✨ Animated (TGS)", callback_data="st_fmt_animated")],
        [InlineKeyboardButton(text="◀️ Back to Main Menu", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_upload_action_keyboard() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="✅ FINISH"), KeyboardButton(text="❌ CANCEL")],
        [KeyboardButton(text="👁️ PREVIEW"), KeyboardButton(text="🗑️ REMOVE LAST")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def get_confirm_create_keyboard(pack_type: str) -> InlineKeyboardMarkup:
    kb = [
        [InlineKeyboardButton(text="🚀 CREATE PACK NOW", callback_data=f"confirm_create_{pack_type}")],
        [InlineKeyboardButton(text="📤 ADD MORE FILES", callback_data="add_more_files")],
        [InlineKeyboardButton(text="❌ CANCEL", callback_data="cancel_upload")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

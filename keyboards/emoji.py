from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_emoji_format_keyboard() -> InlineKeyboardMarkup:
    kb = [
        [InlineKeyboardButton(text="😀 Static Custom Emoji (100x100 WEBP/PNG)", callback_data="em_fmt_static")],
        [InlineKeyboardButton(text="🎬 Video Custom Emoji (100x100 WEBM/GIF)", callback_data="em_fmt_video")],
        [InlineKeyboardButton(text="✨ Animated Custom Emoji (100x100 TGS)", callback_data="em_fmt_animated")],
        [InlineKeyboardButton(text="◀️ Back to Main Menu", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

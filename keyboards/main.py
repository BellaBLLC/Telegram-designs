from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_main_keyboard() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="🎨 Sticker Pack"), KeyboardButton(text="😀 Emoji Pack")],
        [KeyboardButton(text="📦 My Packs"), KeyboardButton(text="⚙️ Settings")],
        [KeyboardButton(text="❓ Help")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def get_main_inline_keyboard() -> InlineKeyboardMarkup:
    kb = [
        [InlineKeyboardButton(text="🎨 Create Sticker Pack", callback_data="create_sticker"),
         InlineKeyboardButton(text="😀 Create Emoji Pack", callback_data="create_emoji")],
        [InlineKeyboardButton(text="📦 My Packs", callback_data="my_packs"),
         InlineKeyboardButton(text="⚙️ Settings", callback_data="settings")],
        [InlineKeyboardButton(text="❓ Help", callback_data="help")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

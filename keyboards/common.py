from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict, Any

def get_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Back", callback_data="main_menu")]
    ])

def get_packs_list_keyboard(packs: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    buttons = []
    for pack in packs:
        icon = "🎨" if pack["pack_type"] == "sticker" else "😀"
        title = pack["title"]
        short_name = pack["short_name"]
        buttons.append([InlineKeyboardButton(text=f"{icon} {title}", callback_data=f"view_pack:{short_name}")])
    
    buttons.append([InlineKeyboardButton(text="◀️ Main Menu", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_pack_details_keyboard(short_name: str, telegram_link: str) -> InlineKeyboardMarkup:
    buttons = []
    if telegram_link:
        buttons.append([InlineKeyboardButton(text="🔗 Open Pack on Telegram", url=telegram_link)])
    
    buttons.append([InlineKeyboardButton(text="➕ Add Stickers/Emojis", callback_data=f"append_pack:{short_name}")])
    buttons.append([InlineKeyboardButton(text="🗑️ Delete Pack", callback_data=f"delete_pack_confirm:{short_name}")])
    buttons.append([InlineKeyboardButton(text="◀️ Back to My Packs", callback_data="my_packs")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_delete_confirm_keyboard(short_name: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚠️ YES, DELETE PERMANENTLY", callback_data=f"delete_pack_do:{short_name}")],
        [InlineKeyboardButton(text="❌ CANCEL", callback_data=f"view_pack:{short_name}")]
    ])

def get_settings_keyboard(default_emoji: str, auto_convert: bool) -> InlineKeyboardMarkup:
    autoconv_str = "✅ Enabled" if auto_convert else "❌ Disabled"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"Default Emoji Tag: {default_emoji}", callback_data="set_default_emoji")],
        [InlineKeyboardButton(text=f"Auto-Convert / Resize: {autoconv_str}", callback_data="toggle_auto_convert")],
        [InlineKeyboardButton(text="◀️ Back", callback_data="main_menu")]
    ])

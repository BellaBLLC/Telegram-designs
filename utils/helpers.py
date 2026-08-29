import re
import unicodedata
from typing import List

def clean_title_for_short_name(text: str) -> str:
    # Convert to lower, replace non-alphanumeric with underscores
    text = text.lower().strip()
    text = re.sub(r'[^a-z0-9_]', '_', text)
    text = re.sub(r'_+', '_', text).strip('_')
    # Must start with a letter
    if text and not text[0].isalpha():
        text = 's_' + text
    if not text:
        text = 'pack'
    return text

def generate_short_name(title: str, bot_username: str, is_emoji_pack: bool = False, custom_suffix: str = "") -> str:
    cleaned = clean_title_for_short_name(title)
    if is_emoji_pack:
        prefix = "e_"
        if not cleaned.startswith("e_"):
            cleaned = prefix + cleaned
    
    suffix = f"_by_{bot_username}" if bot_username else "_by_bot"
    if custom_suffix:
        suffix = f"_{custom_suffix}" + suffix

    # Max total length 64
    max_clean_len = 64 - len(suffix)
    if max_clean_len < 1:
        max_clean_len = 1
    cleaned = cleaned[:max_clean_len].rstrip('_')
    if not cleaned:
        cleaned = "pack"
    
    return f"{cleaned}{suffix}"

def is_valid_emoji(text: str) -> bool:
    if not text:
        return False
    for char in text:
        cat = unicodedata.category(char)
        # So: Symbol, Other or Emoji characters
        if cat in ('So', 'Sk', 'Sm') or ord(char) > 0x2300:
            return True
    return False

def extract_emojis(text: str, default: str = "😀") -> List[str]:
    if not text:
        return [default]
    emojis = []
    for char in text:
        cat = unicodedata.category(char)
        if cat in ('So', 'Sk', 'Sm') or ord(char) > 0x2300:
            emojis.append(char)
    return emojis if emojis else [default]

import os
from typing import List, Dict, Any, Tuple, Optional
from aiogram import Bot
from aiogram.types import InputSticker, FSInputFile, BufferedInputFile
from utils.logging import logger
from services.emoji_validator import EmojiValidator

class EmojiManager:
    """
    Manager for Telegram Custom Emoji Sets.
    Handles creation of custom emoji packs (sticker_type='custom_emoji'),
    additions, deletions, and inspection via Bot API.
    Strictly separated from regular Sticker logic.
    """

    def __init__(self, bot: Bot):
        self.bot = bot

    async def create_emoji_pack(
        self,
        user_id: int,
        title: str,
        short_name: str,
        items: List[Dict[str, Any]], # items contain local_path or file_id, format, emoji_list
        emoji_format: str = "static" # "static", "animated", "video"
    ) -> Tuple[bool, str, str]:
        """
        Creates a new Telegram Custom Emoji set (sticker_type="custom_emoji").
        Returns: (success, result_message_or_link, short_name)
        """
        if not items:
            return False, "No emoji provided to create pack.", short_name

        try:
            input_stickers = []
            for item in items:
                file_source = item.get("local_path") or item.get("file_id")
                emojis = item.get("emoji_list") or ["😀"]
                
                if isinstance(file_source, str) and os.path.exists(file_source):
                    input_file = FSInputFile(file_source)
                elif isinstance(file_source, bytes):
                    input_file = BufferedInputFile(file_source, filename=f"emoji.{'webp' if emoji_format=='static' else 'webm'}")
                else:
                    input_file = file_source # file_id string
                    
                input_stickers.append(InputSticker(
                    sticker=input_file,
                    format=emoji_format,
                    emoji_list=emojis
                ))

            # Call Bot API create_new_sticker_set with sticker_type="custom_emoji"
            success = await self.bot.create_new_sticker_set(
                user_id=user_id,
                name=short_name,
                title=title,
                stickers=input_stickers,
                sticker_type="custom_emoji"
            )

            if success:
                link = f"https://t.me/addemoji/{short_name}"
                logger.info(f"Custom emoji pack '{short_name}' created successfully for user {user_id}.")
                return True, link, short_name
            else:
                return False, "Telegram API returned failure when creating custom emoji set.", short_name

        except Exception as e:
            logger.error(f"Error creating custom emoji pack '{short_name}': {e}", exc_info=True)
            return False, f"Failed to create custom emoji pack: {str(e)}", short_name

    async def add_emoji_to_pack(
        self,
        user_id: int,
        short_name: str,
        file_source: Any,
        emojis: List[str],
        emoji_format: str = "static"
    ) -> Tuple[bool, str]:
        try:
            if isinstance(file_source, str) and os.path.exists(file_source):
                input_file = FSInputFile(file_source)
            elif isinstance(file_source, bytes):
                input_file = BufferedInputFile(file_source, filename="emoji.webp")
            else:
                input_file = file_source

            input_sticker = InputSticker(
                sticker=input_file,
                format=emoji_format,
                emoji_list=emojis or ["😀"]
            )

            success = await self.bot.add_sticker_to_set(
                user_id=user_id,
                name=short_name,
                sticker=input_sticker
            )
            return success, "Custom emoji added successfully." if success else "Failed to add emoji."
        except Exception as e:
            logger.error(f"Error adding custom emoji to '{short_name}': {e}")
            return False, f"Error adding custom emoji: {str(e)}"

    async def delete_emoji_from_pack(self, emoji_file_id: str) -> Tuple[bool, str]:
        try:
            success = await self.bot.delete_sticker_from_set(sticker=emoji_file_id)
            return success, "Custom emoji deleted." if success else "Failed to delete custom emoji."
        except Exception as e:
            logger.error(f"Error deleting custom emoji {emoji_file_id}: {e}")
            return False, f"Error deleting custom emoji: {str(e)}"

    async def delete_emoji_pack(self, short_name: str) -> Tuple[bool, str]:
        try:
            success = await self.bot.delete_sticker_set(name=short_name)
            return success, "Custom emoji pack deleted." if success else "Failed to delete pack."
        except Exception as e:
            logger.error(f"Error deleting custom emoji set '{short_name}': {e}")
            return False, f"Error deleting pack: {str(e)}"

    async def get_emoji_pack(self, short_name: str):
        try:
            return await self.bot.get_sticker_set(name=short_name)
        except Exception as e:
            logger.error(f"Error fetching custom emoji set '{short_name}': {e}")
            return None

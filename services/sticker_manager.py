import os
from typing import List, Dict, Any, Optional, Tuple
from aiogram import Bot
from aiogram.types import InputSticker, FSInputFile, BufferedInputFile
from utils.logging import logger
from services.sticker_validator import StickerValidator

class StickerManager:
    """
    Manager for Telegram Sticker Sets (Regular Stickers).
    Handles sticker set creation, sticker additions, deletions, and pack inspection via Bot API.
    Strictly separated from Custom Emoji logic.
    """

    def __init__(self, bot: Bot):
        self.bot = bot

    async def create_sticker_pack(
        self,
        user_id: int,
        title: str,
        short_name: str,
        items: List[Dict[str, Any]], # items contain local_path or file_id, format, emoji_list
        sticker_format: str = "static" # "static", "animated", "video"
    ) -> Tuple[bool, str, str]:
        """
        Creates a new Telegram sticker set.
        Returns: (success, result_message_or_link, short_name)
        """
        if not items:
            return False, "No stickers provided to create pack.", short_name

        try:
            input_stickers = []
            for item in items:
                file_source = item.get("local_path") or item.get("file_id")
                emojis = item.get("emoji_list") or ["😀"]
                
                if isinstance(file_source, str) and os.path.exists(file_source):
                    input_file = FSInputFile(file_source)
                elif isinstance(file_source, bytes):
                    input_file = BufferedInputFile(file_source, filename=f"sticker.{'webp' if sticker_format=='static' else 'webm'}")
                else:
                    input_file = file_source # file_id string
                    
                input_stickers.append(InputSticker(
                    sticker=input_file,
                    format=sticker_format,
                    emoji_list=emojis
                ))

            # Call Bot API create_new_sticker_set
            success = await self.bot.create_new_sticker_set(
                user_id=user_id,
                name=short_name,
                title=title,
                stickers=input_stickers,
                sticker_type="regular"
            )

            if success:
                link = f"https://t.me/addstickers/{short_name}"
                logger.info(f"Sticker pack '{short_name}' created successfully for user {user_id}.")
                return True, link, short_name
            else:
                return False, "Telegram API returned failure when creating sticker set.", short_name

        except Exception as e:
            logger.error(f"Error creating sticker pack '{short_name}': {e}", exc_info=True)
            return False, f"Failed to create sticker pack: {str(e)}", short_name

    async def add_sticker_to_pack(
        self,
        user_id: int,
        short_name: str,
        file_source: Any, # local_path, bytes, or file_id
        emojis: List[str],
        sticker_format: str = "static"
    ) -> Tuple[bool, str]:
        try:
            if isinstance(file_source, str) and os.path.exists(file_source):
                input_file = FSInputFile(file_source)
            elif isinstance(file_source, bytes):
                input_file = BufferedInputFile(file_source, filename="sticker.webp")
            else:
                input_file = file_source

            input_sticker = InputSticker(
                sticker=input_file,
                format=sticker_format,
                emoji_list=emojis or ["😀"]
            )

            success = await self.bot.add_sticker_to_set(
                user_id=user_id,
                name=short_name,
                sticker=input_sticker
            )
            return success, "Sticker added successfully." if success else "Failed to add sticker."
        except Exception as e:
            logger.error(f"Error adding sticker to '{short_name}': {e}")
            return False, f"Error adding sticker: {str(e)}"

    async def delete_sticker_from_pack(self, sticker_file_id: str) -> Tuple[bool, str]:
        try:
            success = await self.bot.delete_sticker_from_set(sticker=sticker_file_id)
            return success, "Sticker deleted." if success else "Failed to delete sticker."
        except Exception as e:
            logger.error(f"Error deleting sticker {sticker_file_id}: {e}")
            return False, f"Error deleting sticker: {str(e)}"

    async def delete_sticker_pack(self, short_name: str) -> Tuple[bool, str]:
        try:
            success = await self.bot.delete_sticker_set(name=short_name)
            return success, "Sticker pack deleted." if success else "Failed to delete pack."
        except Exception as e:
            logger.error(f"Error deleting sticker set '{short_name}': {e}")
            return False, f"Error deleting pack: {str(e)}"

    async def get_sticker_pack(self, short_name: str):
        try:
            return await self.bot.get_sticker_set(name=short_name)
        except Exception as e:
            logger.error(f"Error fetching sticker set '{short_name}': {e}")
            return None

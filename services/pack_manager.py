import os
import uuid
from typing import Dict, Any, List, Tuple, Optional
from aiogram import Bot
import database
from config import settings
from utils.logging import logger
from utils.file_utils import safe_remove_file
from services.file_processor import FileProcessor
from services.sticker_validator import StickerValidator
from services.emoji_validator import EmojiValidator
from services.sticker_manager import StickerManager
from services.emoji_manager import EmojiManager

class PackManager:
    """
    High-level orchestrator for Telegram Sticker and Custom Emoji Packs.
    Combines validators, file processor, database, and Bot API managers.
    """

    @classmethod
    async def create_pack_from_session(
        cls,
        user_id: int,
        bot: Bot
    ) -> Tuple[bool, str, str]:
        """
        Finalizes batch upload session for user and creates sticker or custom emoji pack on Telegram.
        """
        session = await database.get_upload_session(user_id)
        if not session or not session.get("items"):
            return False, "No items found in active session to create pack.", ""

        pack_type = session["pack_type"]     # 'sticker' or 'emoji'
        pack_format = session["pack_format"] # 'static', 'animated', 'video'
        title = session["title"]
        short_name = session["short_name"]
        items = session["items"]

        processed_items = []
        temp_files_to_clean = []

        try:
            for idx, item in enumerate(items):
                local_path = item.get("local_path")
                file_id = item.get("file_id")
                emojis = item.get("emoji_list") or [session.get("default_emoji", "😀")]

                if local_path and os.path.exists(local_path):
                    # Process & convert file according to pack_type and pack_format
                    ext = ".webp" if pack_format == "static" else (".webm" if pack_format == "video" else ".tgs")
                    out_filename = f"{pack_type}_{uuid.uuid4().hex}{ext}"
                    out_path = os.path.join(settings.TEMP_DIR, out_filename)
                    temp_files_to_clean.append(out_path)

                    if pack_type == "sticker":
                        if pack_format == "static":
                            is_valid, errs, _ = StickerValidator.validate_static(local_path)
                            if not is_valid:
                                # Auto-process
                                success, proc_path, _ = await FileProcessor.process_static_sticker(local_path, out_path, "WEBP")
                                if not success:
                                    return False, f"Failed to process image #{idx+1}: {proc_path}", short_name
                                item_path = proc_path
                            else:
                                item_path = local_path

                        elif pack_format == "video":
                            is_valid, errs, _ = StickerValidator.validate_video(local_path)
                            if not is_valid:
                                success, proc_path, _ = await FileProcessor.process_video(local_path, out_path, (512, 512), False)
                                if not success:
                                    return False, f"Failed to process video #{idx+1}: {proc_path}", short_name
                                item_path = proc_path
                            else:
                                item_path = local_path

                        else: # animated
                            item_path = local_path

                    else: # custom emoji
                        if pack_format == "static":
                            is_valid, errs, _ = EmojiValidator.validate_static(local_path)
                            if not is_valid:
                                success, proc_path, _ = await FileProcessor.process_static_emoji(local_path, out_path, "WEBP")
                                if not success:
                                    return False, f"Failed to process emoji image #{idx+1}: {proc_path}", short_name
                                item_path = proc_path
                            else:
                                item_path = local_path

                        elif pack_format == "video":
                            is_valid, errs, _ = EmojiValidator.validate_video(local_path)
                            if not is_valid:
                                success, proc_path, _ = await FileProcessor.process_video(local_path, out_path, (100, 100), True)
                                if not success:
                                    return False, f"Failed to process emoji video #{idx+1}: {proc_path}", short_name
                                item_path = proc_path
                            else:
                                item_path = local_path

                        else: # animated
                            item_path = local_path

                    processed_items.append({
                        "local_path": item_path,
                        "emoji_list": emojis
                    })
                elif file_id:
                    processed_items.append({
                        "file_id": file_id,
                        "emoji_list": emojis
                    })

            # Delegate creation strictly based on pack_type
            if pack_type == "sticker":
                mgr = StickerManager(bot)
                success, result_link, created_short_name = await mgr.create_sticker_pack(
                    user_id=user_id,
                    title=title,
                    short_name=short_name,
                    items=processed_items,
                    sticker_format=pack_format
                )
            else: # emoji
                mgr = EmojiManager(bot)
                success, result_link, created_short_name = await mgr.create_emoji_pack(
                    user_id=user_id,
                    title=title,
                    short_name=short_name,
                    items=processed_items,
                    emoji_format=pack_format
                )

            if success:
                # Save pack to database
                pack_id = await database.save_pack(
                    user_id=user_id,
                    title=title,
                    short_name=created_short_name,
                    pack_type=pack_type,
                    pack_format=pack_format,
                    telegram_link=result_link
                )
                for pos, p_item in enumerate(processed_items):
                    await database.add_pack_item(
                        pack_id=pack_id,
                        file_id=p_item.get("file_id") or p_item.get("local_path", ""),
                        file_unique_id="",
                        emoji=",".join(p_item.get("emoji_list", ["😀"])),
                        position=pos
                    )
                # Clear active session
                await database.clear_upload_session(user_id)
                return True, result_link, created_short_name
            else:
                return False, result_link, short_name

        finally:
            for tf in temp_files_to_clean:
                safe_remove_file(tf)

    @classmethod
    async def get_user_packs(cls, user_id: int, pack_type: Optional[str] = None):
        return await database.get_user_packs(user_id, pack_type)

    @classmethod
    async def delete_pack(cls, user_id: int, short_name: str, bot: Bot) -> Tuple[bool, str]:
        pack = await database.get_pack_by_short_name(short_name)
        if not pack or pack["user_id"] != user_id:
            return False, "Pack not found or access denied."

        pack_type = pack["pack_type"]
        if pack_type == "sticker":
            mgr = StickerManager(bot)
            success, msg = await mgr.delete_sticker_pack(short_name)
        else:
            mgr = EmojiManager(bot)
            success, msg = await mgr.delete_emoji_pack(short_name)

        if success or "not found" in msg.lower():
            await database.delete_pack(short_name)
            return True, "Pack deleted successfully."
        return False, msg

import os
from typing import Dict, Any, List, Optional
import database
from utils.logging import logger
from utils.file_utils import safe_remove_file

class UploadManager:
    """
    Session queue and batch upload manager.
    Tracks uploaded items in active batch upload sessions.
    """

    @staticmethod
    async def start_session(
        user_id: int,
        pack_type: str,
        pack_format: str,
        title: str,
        short_name: str,
        default_emoji: str = "😀"
    ) -> Dict[str, Any]:
        session_data = {
            "user_id": user_id,
            "pack_type": pack_type,
            "pack_format": pack_format,
            "title": title,
            "short_name": short_name,
            "default_emoji": default_emoji,
            "items": [],
            "status": "collecting"
        }
        await database.save_upload_session(user_id, session_data)
        return session_data

    @staticmethod
    async def get_session(user_id: int) -> Optional[Dict[str, Any]]:
        return await database.get_upload_session(user_id)

    @staticmethod
    async def add_item(user_id: int, item_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        session = await database.get_upload_session(user_id)
        if not session:
            return None
        
        items = session.get("items", [])
        items.append(item_data)
        session["items"] = items
        await database.save_upload_session(user_id, session)
        return session

    @staticmethod
    async def remove_item(user_id: int, index: int) -> Optional[Dict[str, Any]]:
        session = await database.get_upload_session(user_id)
        if not session or "items" not in session:
            return None
            
        items = session["items"]
        if 0 <= index < len(items):
            removed = items.pop(index)
            # Remove local file if present
            local_p = removed.get("local_path")
            if local_p:
                safe_remove_file(local_p)
            session["items"] = items
            await database.save_upload_session(user_id, session)
        return session

    @staticmethod
    async def clear_session(user_id: int):
        session = await database.get_upload_session(user_id)
        if session:
            for item in session.get("items", []):
                local_p = item.get("local_path")
                if local_p:
                    safe_remove_file(local_p)
        await database.clear_upload_session(user_id)

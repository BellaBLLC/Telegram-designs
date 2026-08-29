import aiosqlite
import json
from typing import Optional, List, Dict, Any
from config import settings
from utils.logging import logger

async def init_db():
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                is_admin INTEGER DEFAULT 0,
                default_emoji TEXT DEFAULT '😀',
                auto_convert INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS packs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                short_name TEXT UNIQUE NOT NULL,
                pack_type TEXT NOT NULL, -- 'sticker' or 'emoji'
                pack_format TEXT NOT NULL, -- 'static', 'animated', 'video'
                telegram_link TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS pack_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pack_id INTEGER NOT NULL,
                file_id TEXT NOT NULL,
                file_unique_id TEXT,
                emoji TEXT NOT NULL DEFAULT '😀',
                position INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (pack_id) REFERENCES packs (id) ON DELETE CASCADE
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS active_upload_sessions (
                user_id INTEGER PRIMARY KEY,
                pack_type TEXT NOT NULL,
                pack_format TEXT NOT NULL,
                title TEXT NOT NULL,
                short_name TEXT NOT NULL,
                default_emoji TEXT DEFAULT '😀',
                items_json TEXT DEFAULT '[]',
                status TEXT DEFAULT 'collecting',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await db.commit()
        logger.info("Database initialized successfully.")

async def upsert_user(
    user_id: int,
    username: Optional[str] = None,
    is_admin: Optional[bool] = None,
    default_emoji: Optional[str] = None,
    auto_convert: Optional[bool] = None
):
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        async with db.execute("SELECT user_id, username, is_admin, default_emoji, auto_convert FROM users WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            
        if row:
            curr_username = username if username is not None else row[1]
            curr_admin = int(is_admin) if is_admin is not None else row[2]
            curr_emoji = default_emoji if default_emoji is not None else row[3]
            curr_autoconv = int(auto_convert) if auto_convert is not None else row[4]
            
            await db.execute("""
                UPDATE users SET username = ?, is_admin = ?, default_emoji = ?, auto_convert = ?
                WHERE user_id = ?
            """, (curr_username, curr_admin, curr_emoji, curr_autoconv, user_id))
        else:
            admin_val = int(is_admin) if is_admin is not None else (1 if user_id in settings.admin_ids else 0)
            emoji_val = default_emoji or '😀'
            autoconv_val = int(auto_convert) if auto_convert is not None else 1
            await db.execute("""
                INSERT INTO users (user_id, username, is_admin, default_emoji, auto_convert)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, username, admin_val, emoji_val, autoconv_val))
        await db.commit()

async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def is_user_admin(user_id: int) -> bool:
    if user_id in settings.admin_ids:
        return True
    user = await get_user(user_id)
    return bool(user and user.get("is_admin"))

async def save_pack(
    user_id: int,
    title: str,
    short_name: str,
    pack_type: str,
    pack_format: str,
    telegram_link: str
) -> int:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO packs (user_id, title, short_name, pack_type, pack_format, telegram_link)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, title, short_name, pack_type, pack_format, telegram_link))
        await db.commit()
        return cursor.lastrowid

async def get_user_packs(user_id: int, pack_type: Optional[str] = None) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if pack_type:
            query = "SELECT * FROM packs WHERE user_id = ? AND pack_type = ? ORDER BY created_at DESC"
            params = (user_id, pack_type)
        else:
            query = "SELECT * FROM packs WHERE user_id = ? ORDER BY created_at DESC"
            params = (user_id,)
        
        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def get_pack_by_short_name(short_name: str) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM packs WHERE short_name = ?", (short_name,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def delete_pack(short_name: str) -> bool:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute("DELETE FROM packs WHERE short_name = ?", (short_name,))
        await db.commit()
        return True

async def add_pack_item(pack_id: int, file_id: str, file_unique_id: str, emoji: str, position: int = 0):
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO pack_items (pack_id, file_id, file_unique_id, emoji, position)
            VALUES (?, ?, ?, ?, ?)
        """, (pack_id, file_id, file_unique_id, emoji, position))
        await db.commit()

async def get_pack_items(pack_id: int) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM pack_items WHERE pack_id = ? ORDER BY position ASC", (pack_id,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def save_upload_session(user_id: int, session_data: Dict[str, Any]):
    items_json = json.dumps(session_data.get("items", []))
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO active_upload_sessions (user_id, pack_type, pack_format, title, short_name, default_emoji, items_json, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                pack_type = excluded.pack_type,
                pack_format = excluded.pack_format,
                title = excluded.title,
                short_name = excluded.short_name,
                default_emoji = excluded.default_emoji,
                items_json = excluded.items_json,
                status = excluded.status,
                updated_at = CURRENT_TIMESTAMP
        """, (
            user_id,
            session_data.get("pack_type", "sticker"),
            session_data.get("pack_format", "static"),
            session_data.get("title", ""),
            session_data.get("short_name", ""),
            session_data.get("default_emoji", "😀"),
            items_json,
            session_data.get("status", "collecting")
        ))
        await db.commit()

async def get_upload_session(user_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM active_upload_sessions WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            res = dict(row)
            res["items"] = json.loads(res.get("items_json") or "[]")
            return res

async def clear_upload_session(user_id: int):
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute("DELETE FROM active_upload_sessions WHERE user_id = ?", (user_id,))
        await db.commit()

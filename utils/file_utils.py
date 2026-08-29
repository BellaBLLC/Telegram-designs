import os
import shutil
import aiofiles
from utils.logging import logger

async def save_bytes_to_file(data: bytes, target_path: str) -> str:
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    async with aiofiles.open(target_path, 'wb') as f:
        await f.write(data)
    return target_path

def safe_remove_file(file_path: str) -> None:
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        logger.warning(f"Failed to remove temp file {file_path}: {e}")

def safe_remove_dir(dir_path: str) -> None:
    try:
        if dir_path and os.path.exists(dir_path):
            shutil.rmtree(dir_path, ignore_errors=True)
    except Exception as e:
        logger.warning(f"Failed to remove temp directory {dir_path}: {e}")

def get_file_size_kb(file_path: str) -> float:
    if os.path.exists(file_path):
        return os.path.getsize(file_path) / 1024.0
    return 0.0

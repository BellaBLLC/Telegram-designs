import os
import gzip
import json
from typing import Tuple, List, Dict, Any
from PIL import Image
from utils.logging import logger

class EmojiValidator:
    """
    Validator specifically for Telegram CUSTOM EMOJI.
    Rule: Custom emoji have strict 100x100 canvas dimension requirements.
    Never use sticker validation rules for custom emoji.
    """
    
    STATIC_MAX_SIZE_KB = 128
    ANIMATED_MAX_SIZE_KB = 64
    VIDEO_MAX_SIZE_KB = 128
    
    REQUIRED_DIM = 100
    MAX_VIDEO_DURATION_SEC = 3.0

    @classmethod
    def validate_static(cls, file_path: str) -> Tuple[bool, List[str], Dict[str, Any]]:
        errors = []
        info = {"type": "static", "format": None, "width": 0, "height": 0, "size_kb": 0}
        
        if not os.path.exists(file_path):
            return False, ["File does not exist."], info
            
        size_kb = os.path.getsize(file_path) / 1024.0
        info["size_kb"] = size_kb
        
        if size_kb > cls.STATIC_MAX_SIZE_KB:
            errors.append(f"File size {size_kb:.1f}KB exceeds custom emoji limit of {cls.STATIC_MAX_SIZE_KB}KB.")
            
        try:
            with Image.open(file_path) as img:
                info["width"], info["height"] = img.size
                info["format"] = img.format.lower() if img.format else "unknown"
                
                if info["format"] not in ["png", "webp"]:
                    errors.append(f"Format '{info['format']}' is not supported for custom emoji (must be PNG or WEBP).")
                    
                w, h = info["width"], info["height"]
                if w != cls.REQUIRED_DIM or h != cls.REQUIRED_DIM:
                    errors.append(f"Custom emoji dimensions must be EXACTLY {cls.REQUIRED_DIM}x{cls.REQUIRED_DIM}px (got {w}x{h}px).")
        except Exception as e:
            errors.append(f"Invalid image file: {e}")
            
        return len(errors) == 0, errors, info

    @classmethod
    def validate_animated(cls, file_path: str) -> Tuple[bool, List[str], Dict[str, Any]]:
        errors = []
        info = {"type": "animated", "format": "tgs", "size_kb": 0}
        
        if not os.path.exists(file_path):
            return False, ["File does not exist."], info
            
        size_kb = os.path.getsize(file_path) / 1024.0
        info["size_kb"] = size_kb
        
        if size_kb > cls.ANIMATED_MAX_SIZE_KB:
            errors.append(f"File size {size_kb:.1f}KB exceeds animated emoji limit of {cls.ANIMATED_MAX_SIZE_KB}KB.")
            
        try:
            with gzip.open(file_path, 'rb') as gz:
                content = gz.read()
                data = json.loads(content.decode('utf-8'))
                if "v" not in data or "fr" not in data:
                    errors.append("Invalid TGS Lottie structure.")
                else:
                    info["fps"] = data.get("fr")
                    w, h = data.get("w", 100), data.get("h", 100)
                    if w != cls.REQUIRED_DIM or h != cls.REQUIRED_DIM:
                        errors.append(f"TGS animation dimensions must be {cls.REQUIRED_DIM}x{cls.REQUIRED_DIM}px (got {w}x{h}px).")
        except Exception as e:
            errors.append(f"File is not a valid TGS (gzip lottie animation): {e}")
            
        return len(errors) == 0, errors, info

    @classmethod
    def validate_video(cls, file_path: str) -> Tuple[bool, List[str], Dict[str, Any]]:
        errors = []
        info = {"type": "video", "format": "webm", "size_kb": 0}
        
        if not os.path.exists(file_path):
            return False, ["File does not exist."], info
            
        size_kb = os.path.getsize(file_path) / 1024.0
        info["size_kb"] = size_kb
        
        if size_kb > cls.VIDEO_MAX_SIZE_KB:
            errors.append(f"File size {size_kb:.1f}KB exceeds video emoji limit of {cls.VIDEO_MAX_SIZE_KB}KB.")
            
        if not file_path.lower().endswith(".webm"):
            errors.append("Video custom emoji file must be in WEBM format.")
            
        return len(errors) == 0, errors, info

    @classmethod
    def validate_file(cls, file_path: str, target_format: str) -> Tuple[bool, List[str], Dict[str, Any]]:
        if target_format == "static":
            return cls.validate_static(file_path)
        elif target_format == "animated":
            return cls.validate_animated(file_path)
        elif target_format == "video":
            return cls.validate_video(file_path)
        else:
            return False, [f"Unknown target format: {target_format}"], {}

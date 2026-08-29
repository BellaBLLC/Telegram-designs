import os
import asyncio
from typing import Tuple, Optional
from PIL import Image, ImageOps
from utils.logging import logger
from utils.file_utils import get_file_size_kb

class FileProcessor:
    """
    Automated file processor and converter for Stickers and Custom Emojis.
    Handles image scaling, padding, transparency, and FFmpeg video conversions.
    """

    @staticmethod
    async def process_static_sticker(
        input_path: str,
        output_path: str,
        output_format: str = "WEBP"
    ) -> Tuple[bool, str, float]:
        """
        Resize image for static sticker: max side 512px, preserving aspect ratio.
        Output format: WEBP or PNG.
        """
        try:
            with Image.open(input_path) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode not in ("RGBA", "LA"):
                    img = img.convert("RGBA")
                
                width, height = img.size
                if width > height:
                    new_width = 512
                    new_height = int(round(height * (512.0 / width)))
                else:
                    new_height = 512
                    new_width = int(round(width * (512.0 / height)))
                
                # Make sure min side is at least 1
                new_width = max(1, new_width)
                new_height = max(1, new_height)

                resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                quality = 95
                resized.save(output_path, format=output_format.upper(), quality=quality, optimize=True)
                
                # If file > 512KB, reduce quality
                while get_file_size_kb(output_path) > 512.0 and quality > 30:
                    quality -= 10
                    resized.save(output_path, format=output_format.upper(), quality=quality, optimize=True)

            size_kb = get_file_size_kb(output_path)
            return True, output_path, size_kb
        except Exception as e:
            logger.error(f"Error processing static sticker {input_path}: {e}")
            return False, str(e), 0.0

    @staticmethod
    async def process_static_emoji(
        input_path: str,
        output_path: str,
        output_format: str = "WEBP"
    ) -> Tuple[bool, str, float]:
        """
        Resize image for custom emoji: EXACT 100x100 canvas.
        Image is fitted into a 100x100 transparent canvas preserving aspect ratio.
        """
        try:
            with Image.open(input_path) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode not in ("RGBA", "LA"):
                    img = img.convert("RGBA")
                
                width, height = img.size
                scale = min(100.0 / width, 100.0 / height)
                new_w = max(1, int(round(width * scale)))
                new_h = max(1, int(round(height * scale)))
                
                resized_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                
                # Create 100x100 transparent canvas
                canvas = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
                paste_x = (100 - new_w) // 2
                paste_y = (100 - new_h) // 2
                canvas.paste(resized_img, (paste_x, paste_y), resized_img)
                
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                quality = 95
                canvas.save(output_path, format=output_format.upper(), quality=quality, optimize=True)
                
                # Ensure <= 128KB
                while get_file_size_kb(output_path) > 128.0 and quality > 30:
                    quality -= 10
                    canvas.save(output_path, format=output_format.upper(), quality=quality, optimize=True)

            size_kb = get_file_size_kb(output_path)
            return True, output_path, size_kb
        except Exception as e:
            logger.error(f"Error processing static custom emoji {input_path}: {e}")
            return False, str(e), 0.0

    @staticmethod
    async def process_video(
        input_path: str,
        output_path: str,
        target_dim: Tuple[int, int] = (512, 512),
        is_exact_dim: bool = False,
        max_duration: float = 3.0,
        max_size_kb: float = 256.0
    ) -> Tuple[bool, str, float]:
        """
        Convert video/GIF to WEBM (VP9 codec, no audio stream, <= 3s duration).
        """
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            target_w, target_h = target_dim
            if is_exact_dim:
                # Force exact 100x100 canvas with padding or scale
                vf_scale = f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:color=0x00000000"
            else:
                # One side target_w, other <= target_h
                vf_scale = f"scale='if(gt(iw,ih),{target_w},-1)':'if(gt(iw,ih),-1,{target_h})'"

            cmd = [
                "ffmpeg", "-y",
                "-i", input_path,
                "-t", str(max_duration),
                "-vf", f"{vf_scale},fps=fps=30",
                "-c:v", "libvpx-vp9",
                "-b:v", "256k",
                "-crf", "30",
                "-an",  # no audio
                output_path
            ]

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await proc.communicate()

            if proc.returncode != 0:
                err_msg = stderr.decode('utf-8', errors='ignore')
                logger.error(f"FFmpeg failed: {err_msg}")
                return False, f"FFmpeg error: {err_msg[:200]}", 0.0

            size_kb = get_file_size_kb(output_path)
            if size_kb > max_size_kb:
                # Re-run with lower bitrate
                cmd_tight = [
                    "ffmpeg", "-y",
                    "-i", input_path,
                    "-t", str(max_duration),
                    "-vf", f"{vf_scale},fps=fps=24",
                    "-c:v", "libvpx-vp9",
                    "-b:v", "150k",
                    "-crf", "38",
                    "-an",
                    output_path
                ]
                proc2 = await asyncio.create_subprocess_exec(
                    *cmd_tight,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await proc2.communicate()
                size_kb = get_file_size_kb(output_path)

            return True, output_path, size_kb
        except Exception as e:
            logger.error(f"Error processing video {input_path}: {e}")
            return False, str(e), 0.0

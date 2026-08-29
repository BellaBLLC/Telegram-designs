import unittest
import asyncio
import os
import tempfile
from PIL import Image

from services.sticker_validator import StickerValidator
from services.emoji_validator import EmojiValidator
from services.file_processor import FileProcessor
from utils.helpers import generate_short_name, clean_title_for_short_name, extract_emojis

class TestValidatorsAndProcessors(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_short_name_generation(self):
        short = generate_short_name("My Test Pack", "mybot", is_emoji_pack=False)
        self.assertTrue(short.endswith("_by_mybot"))
        self.assertTrue(short.startswith("my_test_pack"))

        emoji_short = generate_short_name("Cool Emojis", "mybot", is_emoji_pack=True)
        self.assertTrue(emoji_short.endswith("_by_mybot"))
        self.assertTrue(emoji_short.startswith("e_cool_emojis"))

    def test_extract_emojis(self):
        self.assertEqual(extract_emojis("Hello 😀 World"), ["😀"])
        self.assertEqual(extract_emojis("No emoji here", default="⭐"), ["⭐"])

    def test_static_sticker_processor(self):
        # Create a test 800x600 image
        img_path = os.path.join(self.temp_dir, "test_large.png")
        out_path = os.path.join(self.temp_dir, "test_sticker.webp")
        
        img = Image.new("RGBA", (800, 600), (255, 0, 0, 255))
        img.save(img_path, format="PNG")

        success, path, size_kb = asyncio.run(
            FileProcessor.process_static_sticker(img_path, out_path, "WEBP")
        )
        self.assertTrue(success)
        self.assertTrue(os.path.exists(out_path))

        # Validate dimensions
        with Image.open(out_path) as res_img:
            w, h = res_img.size
            self.assertEqual(w, 512)
            self.assertEqual(h, 384) # 600 * 512 / 800 = 384

        is_valid, errs, info = StickerValidator.validate_static(out_path)
        self.assertTrue(is_valid, f"Validation errors: {errs}")

    def test_static_emoji_processor(self):
        img_path = os.path.join(self.temp_dir, "test_large.png")
        out_path = os.path.join(self.temp_dir, "test_emoji.webp")
        
        img = Image.new("RGBA", (400, 200), (0, 255, 0, 255))
        img.save(img_path, format="PNG")

        success, path, size_kb = asyncio.run(
            FileProcessor.process_static_emoji(img_path, out_path, "WEBP")
        )
        self.assertTrue(success)
        self.assertTrue(os.path.exists(out_path))

        # Check exact 100x100 canvas dimension
        with Image.open(out_path) as res_img:
            w, h = res_img.size
            self.assertEqual(w, 100)
            self.assertEqual(h, 100)

        is_valid, errs, info = EmojiValidator.validate_static(out_path)
        self.assertTrue(is_valid, f"Emoji validation errors: {errs}")

if __name__ == "__main__":
    unittest.main()

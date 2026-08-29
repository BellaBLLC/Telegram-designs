# Telegram Sticker & Custom Emoji Batch Manager

A production-ready Telegram bot built with **Python 3.11+**, **aiogram 3.x**, and **FFmpeg** designed to eliminate tedious manual single-file uploads when creating **Telegram Sticker Packs** and **Telegram Custom Emoji Packs**.

---

## 🎨 STICKER PACKS vs 😀 CUSTOM EMOJI PACKS

This bot strictly separates regular sticker packs and custom emoji packs:

| Feature | 🎨 Sticker Packs | 😀 Custom Emoji Packs |
| :--- | :--- | :--- |
| **Telegram Type** | `regular` sticker set | `custom_emoji` sticker set |
| **Canvas Dimensions** | Max side 512px (ratio preserved) | **EXACTLY 100x100px** canvas |
| **Static Format** | PNG / WEBP (Max 512KB) | PNG / WEBP (Max 128KB) |
| **Video Format** | WEBM (VP9, max 3s, 256KB) | WEBM (VP9, max 3s, 128KB) |
| **Animated Format**| TGS Lottie (gzip, max 3s, 64KB) | TGS Lottie (gzip, max 3s, 64KB) |
| **Telegram Link** | `https://t.me/addstickers/<short_name>` | `https://t.me/addstickers/<short_name>` |

---

## 🚀 PRIMARY WORKFLOW

```text
/start
  │
  ├── 🎨 Sticker Pack  ──> Format -> Title ──> Batch Upload Files ──> ✅ Finish ──> Receive Link
  ├── 😀 Emoji Pack    ──> Format -> Title ──> Batch Upload Files ──> ✅ Finish ──> Receive Link
  ├── 📦 My Packs      ──> View created packs, links, and manage/delete
  ├── ⚙️ Settings      ──> Change default emoji tag & toggle auto-conversion
  └── ❓ Help          ──> Usage instructions
```

---

## 🛠️ ARCHITECTURE & SOURCE TREE

```text
Telegram-designs/
├── bot.py                     # Main bot entry point & polling runner
├── config.py                  # Environment configuration & settings
├── database.py                # SQLite async database layer (aiosqlite)
├── requirements.txt           # Python dependencies
├── .env.example               # Environment template
├── .gitignore                 # Git ignore rules
├── Dockerfile                 # Container image build instructions
├── render.yaml                # Render worker deployment manifest
├── README.md                  # Project documentation
│
├── handlers/                  # aiogram 3.x routers
│   ├── start.py               # Main menu & authorization filter
│   ├── sticker_packs.py       # Sticker pack creation FSM
│   ├── emoji_packs.py         # Custom emoji pack creation FSM
│   ├── upload.py              # Batch upload session handler
│   ├── packs.py               # My Packs management router
│   ├── settings.py            # User settings router
│   └── admin.py               # Admin panel commands
│
├── services/                  # Business logic & services
│   ├── sticker_validator.py   # Dedicated StickerValidator
│   ├── emoji_validator.py     # Dedicated EmojiValidator
│   ├── file_processor.py      # Image & FFmpeg video auto-converter
│   ├── sticker_manager.py     # StickerManager (Bot API wrapper)
│   ├── emoji_manager.py       # EmojiManager (Bot API wrapper)
│   ├── upload_manager.py      # Session queue & batch upload tracker
│   └── pack_manager.py        # High-level pack orchestrator
│
├── keyboards/                 # Reply & Inline keyboards
│   ├── main.py
│   ├── stickers.py
│   ├── emoji.py
│   └── common.py
│
└── utils/                     # Utility helpers & logging
    ├── logging.py
    ├── file_utils.py
    └── helpers.py
```

---

## 🔒 AUTHORIZATION

This is a private bot. Only Telegram User IDs specified in `ADMIN_IDS` (comma-separated) or added via `/addadmin <user_id>` are permitted to use the bot.

Unauthorized users receive:
```text
❌ You aren't authorized to use this bot.
```

---

## ⚠️ TELEGRAM API LIMITATIONS

When building Telegram Sticker and Custom Emoji packs via the Telegram Bot API:

1. **Short Name Format Requirement**:
   - Every sticker set or custom emoji set short name **must** end with `_by_<bot_username>` (e.g., `my_stickers_by_mybot`).
   - Short names can contain only English letters, digits, and underscores, and must start with a letter (1–64 characters long).
2. **Custom Emoji Creation Endpoint**:
   - The Telegram Bot API creates custom emoji sets using `createNewStickerSet` with parameter `sticker_type="custom_emoji"`.
3. **Canvas Size Constraints**:
   - Custom emoji **must** be exactly **100x100 pixels**. Standard stickers accept max 512px on the longest side.
   - The bot automatically pads and scales images/videos to conform to 100x100px for custom emojis and 512x512px max for stickers.
4. **Video Codec Restrictions**:
   - Video stickers/emojis must be in **WEBM** format encoded with **VP9 codec**, muted (no audio stream), 30 FPS or less, and max 3 seconds long.
5. **Telegram Premium for Using Custom Emoji**:
   - Telegram requires users to have Telegram Premium to send custom emojis in chats, although bots can create custom emoji sets for any user.

---

## 📋 RUN CHECKLIST

Follow these exact commands to run and test the bot locally or in production:

### 1. Clone & Set Up Environment
```bash
cp .env.example .env
# Edit .env and set your BOT_TOKEN and ADMIN_IDS
```

### 2. Install FFmpeg (Required for Video Processing)
```bash
# Ubuntu / Debian
sudo apt-get update && sudo apt-get install -y ffmpeg

# macOS (Homebrew)
brew install ffmpeg
```

### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Bot
```bash
python bot.py
```

### 5. Docker Run (Alternative)
```bash
docker build -t telegram-sticker-bot .
docker run -d --env-file .env telegram-sticker-bot
```

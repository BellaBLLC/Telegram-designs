from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database
from keyboards.common import get_packs_list_keyboard, get_pack_details_keyboard, get_delete_confirm_keyboard
from keyboards.main import get_main_keyboard
from services.pack_manager import PackManager
from handlers.start import check_auth

router = Router()

@router.message(F.text == "📦 My Packs")
@router.callback_query(F.data == "my_packs")
async def show_my_packs(event, state: FSMContext):
    if not await check_auth(event):
        return

    await state.clear()
    user_id = event.from_user.id
    packs = await PackManager.get_user_packs(user_id)

    if not packs:
        text = "📦 MY PACKS\n\nYou haven't created any sticker or custom emoji packs yet."
        if isinstance(event, Message):
            await event.answer(text, reply_markup=get_main_keyboard())
        elif isinstance(event, CallbackQuery):
            await event.message.edit_text(text, reply_markup=get_packs_list_keyboard([]))
            await event.answer()
        return

    text = f"📦 MY PACKS ({len(packs)} total)\n\nSelect a pack to manage:"
    kb = get_packs_list_keyboard(packs)

    if isinstance(event, Message):
        await event.answer(text, reply_markup=kb)
    elif isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=kb)
        await event.answer()

@router.callback_query(F.data.startswith("view_pack:"))
async def view_pack_details(callback: CallbackQuery):
    if not await check_auth(callback):
        return

    short_name = callback.data.split(":", 1)[1]
    pack = await database.get_pack_by_short_name(short_name)

    if not pack:
        await callback.answer("Pack not found.", show_alert=True)
        return

    icon = "🎨" if pack["pack_type"] == "sticker" else "😀"
    pack_type_str = "Sticker Pack" if pack["pack_type"] == "sticker" else "Custom Emoji Pack"

    text = (
        f"{icon} {pack['title'].upper()}\n\n"
        f"Type: {pack_type_str}\n"
        f"Format: {pack['pack_format'].upper()}\n"
        f"Short Name: {pack['short_name']}\n"
        f"Created: {pack['created_at']}\n"
    )

    await callback.message.edit_text(
        text,
        reply_markup=get_pack_details_keyboard(short_name, pack.get("telegram_link"))
    )
    await callback.answer()

@router.callback_query(F.data.startswith("delete_pack_confirm:"))
async def confirm_delete_pack(callback: CallbackQuery):
    if not await check_auth(callback):
        return

    short_name = callback.data.split(":", 1)[1]
    text = (
        f"⚠️ ARE YOU SURE?\n\n"
        f"Are you sure you want to delete pack '{short_name}'?\n"
        "This action cannot be undone."
    )
    await callback.message.edit_text(text, reply_markup=get_delete_confirm_keyboard(short_name))
    await callback.answer()

@router.callback_query(F.data.startswith("delete_pack_do:"))
async def execute_delete_pack(callback: CallbackQuery, bot):
    if not await check_auth(callback):
        return

    short_name = callback.data.split(":", 1)[1]
    user_id = callback.from_user.id

    success, msg = await PackManager.delete_pack(user_id, short_name, bot)

    if success:
        await callback.message.edit_text(f"✅ Pack '{short_name}' deleted successfully.")
    else:
        await callback.message.edit_text(f"❌ Failed to delete pack:\n{msg}")
    await callback.answer()

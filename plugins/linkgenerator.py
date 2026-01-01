from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from bot import Bot
import asyncio, re
from helper import *

# DB CHANNEL
DB_ID = -1002705815497
DB_USERNAME = None   # example: "MyDBChannel"
DEFAULT_DB_CHANNEL_ID = [DB_ID]   # required for decoder to match


# ============================================================
# BASE64 ENCODER (SYNC – DO NOT USE await)
# ============================================================

from base64 import urlsafe_b64encode

def encode(text: str) -> str:
    return urlsafe_b64encode(text.encode()).decode()


# ============================================================
# EXTRACT MESSAGE ID
# ============================================================

async def get_message_id(client, msg: Message):
    # Forward from channel
    if msg.forward_from_chat:
        return msg.forward_from_message_id if msg.forward_from_chat.id == DB_ID else 0

    # Hidden forward → reject
    if msg.forward_sender_name:
        return 0

    # Links
    if msg.text:
        m = re.match(r"https://t\.me/(?:c/)?([^/]+)/(\d+)", msg.text)
        if not m:
            return 0

        channel_part, mid = m.group(1), int(m.group(2))

        # /c/ links (private channels)
        if channel_part.isdigit():
            return mid if int(f"-100{channel_part}") == DB_ID else 0

        # username links
        if DB_USERNAME and channel_part.lower() == DB_USERNAME.lower():
            return mid

    return 0


# ============================================================
# ASK USER FOR VALID MESSAGE
# ============================================================

async def ask_msg(client, uid: int, text: str):
    while True:
        try:
            m = await client.ask(
                uid,
                text,
                filters=filters.forwarded | (filters.text & ~filters.forwarded),
                timeout=60
            )
        except asyncio.TimeoutError:
            return None

        mid = await get_message_id(client, m)
        if mid:
            return mid

        await m.reply("❌ This message is not from the DB channel", quote=True)


# ============================================================
# /genlink → SINGLE FILE
# ============================================================

@Bot.on_message(filters.command("genlink") & filters.private & is_admin)
async def genlink(client: Client, message: Message):
    uid = message.from_user.id

    mid = await ask_msg(client, uid, "<blockquote><b>ғᴏʀᴡᴀʀᴅ ᴍsɢ ᴏʀ sᴇɴᴅ ʟɪɴᴋ:</b></blockquote>")
    if not mid:
        return

    # NO await here (important)
    encoded = encode(f"get-{mid * abs(DB_ID)}")
    link = f"https://t.me/{client.username}?start={encoded}"

    btn = [[InlineKeyboardButton("🔁 sʜᴀʀᴇ ɪᴛ", url=f"https://telegram.me/share/url?url={link}")]]

    await message.reply_text(
        f"<b>ʜᴇʀᴇ ɪs ʏᴏᴜʀ ʟɪɴᴋ\n\n{link}</b>",
        reply_markup=InlineKeyboardMarkup(btn),
        disable_web_page_preview=True
    )


# ============================================================
# /batch → RANGE (FIRST → LAST)
# ============================================================

@Bot.on_message(filters.command("batch") & filters.private & is_admin)
async def batch(client: Client, message: Message):
    uid = message.from_user.id

    first = await ask_msg(client, uid, "<blockquote><b>ғᴏʀᴡᴀʀᴅ ғɪʀsᴛ ᴍsɢ ᴏʀ sᴇɴᴅ ʟɪɴᴋ:</b></blockquote>")
    if not first:
        return

    last = await ask_msg(client, uid, "<blockquote><b>ғᴏʀᴡᴀʀᴅ ʟᴀsᴛ ᴍsɢ ᴏʀ sᴇɴᴅ ʟɪɴᴋ:</b></blockquote>")
    if not last:
        return

    encoded = encode(f"get-{first * abs(DB_ID)}-{last * abs(DB_ID)}")
    link = f"https://t.me/{client.username}?start={encoded}"

    btn = [[InlineKeyboardButton("🔁 sʜᴀʀᴇ ɪᴛ", url=f"https://telegram.me/share/url?url={link}")]]

    await message.reply_text(
        f"<b>ʜᴇʀᴇ ɪs ʏᴏᴜʀ ʟɪɴᴋ\n\n{link}</b>",
        reply_markup=InlineKeyboardMarkup(btn),
        disable_web_page_preview=True
    )

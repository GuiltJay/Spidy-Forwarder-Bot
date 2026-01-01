import asyncio, random
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import *
from helper import *
from plugins import web_server

TARGET_CHANNEL = -1002822462616
POST_INTERVAL = 1200
autopost_enabled = True  # default enabled
autopost_task = None

START_ID = 5
END_ID = 172108
recent_msgs = []
used_msgs = set()
PREVIEW_IMAGES = [
    "https://i.ibb.co/zwsDx4g/image.jpg",
    "https://i.ibb.co/7d0q47Rx/image.jpg",
    "https://i.ibb.co/0j42VnQX/image.jpg",
    "https://i.ibb.co/v4nGFxNP/image.jpg",
    "https://i.ibb.co/JWcyNwSw/image.jpg",
]

def preload_manual_range():
    recent_msgs.clear()
    recent_msgs.extend(range(START_ID, END_ID + 1))
    print(f"✅ Loaded {len(recent_msgs)} message IDs from {START_ID}–{END_ID}")

async def safe_get_message(bot, chat_id, msg_id, retries=3, delay=1):
    for attempt in range(retries):
        try:
            msg = await bot.get_messages(chat_id, msg_id)
            return msg
        except Exception as e:
            print(f"⚠️ Fetch attempt {attempt+1} failed for message {msg_id}: {e}")
            await asyncio.sleep(delay)
    return None

async def safe_send_photo(bot, chat_id, photo, caption, retries=3, delay=1):
    for attempt in range(retries):
        try:
            await bot.send_photo(chat_id, photo=photo, caption=caption)
            return True
        except Exception as e:
            print(f"⚠️ Send attempt {attempt+1} failed: {e}")
            await asyncio.sleep(delay)
    return False

async def auto_poster(bot, target_channel, interval):
    preload_manual_range()
    await asyncio.sleep(5)
    db_id = abs(MONITOR_CHANNELS[0])

    try:
        while True:
            available = [m for m in recent_msgs if m not in used_msgs]
            if not available:
                print("ℹ️ No new messages left. Resetting used list...")
                used_msgs.clear()
                available = recent_msgs.copy()

            available.sort()
            total_available = len(available)
            max_batch = 30

            if total_available > max_batch:
                possible_sizes = list(range(10, max_batch + 1))
                weights = [i for i in possible_sizes]
                batch_size = random.choices(possible_sizes, weights=weights, k=1)[0]
            else:
                batch_size = total_available

            start_idx = random.randint(0, total_available - batch_size)
            selected = available[start_idx:start_idx + batch_size]

            valid_selected = []
            for msg_id in selected:
                msg = await safe_get_message(bot, MONITOR_CHANNELS[0], msg_id)
                if msg and any([msg.text, msg.caption, msg.photo, msg.video, msg.document, msg.animation]):
                    valid_selected.append(msg_id)
                else:
                    print(f"⚠️ Skipping empty/deleted message: {msg_id}")
                await asyncio.sleep(1)  # buffer to avoid throttling

            if not valid_selected:
                print("⚠️ No valid messages found, retrying...")
                await asyncio.sleep(interval)
                continue

            used_msgs.update(valid_selected)

            try:
                if len(valid_selected) == 1:
                    msg_id = valid_selected[0]
                    base64_string = encode(f"get-{msg_id * db_id}")
                    link = f"https://t.me/{bot.username}?start={base64_string}"
                    caption = f"<b>sɪɴɢʟᴇ ғɪʟᴇ ᴘᴀᴄᴋ 🔞\n\n<blockquote>{link}</blockquote></b>"
                else:
                    first_id, last_id = valid_selected[0], valid_selected[-1]
                    base64_string = encode(f"get-{first_id * db_id}-{last_id * db_id}")
                    link = f"https://t.me/{bot.username}?start={base64_string}"
                    caption = f"<b>ғʀᴇᴇ ᴘᴀᴄᴋ ᴏғ {len(valid_selected)} ғɪʟᴇs 😍\n\n<blockquote>{link}</blockquote></b>"

                keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("▶️ ᴡᴀᴛᴄʜ ɴᴏᴡ", url=link)]])

                success = await safe_send_photo(bot, target_channel, random.choice(PREVIEW_IMAGES), caption)
                if success:
                    print(f"✅ Posted range {valid_selected[0]}–{valid_selected[-1]} ({len(valid_selected)} files)")
                else:
                    print(f"❌ Failed to post batch after retries")

            except Exception as e:
                print(f"❌ Unexpected error while sending batch: {e}")

            await asyncio.sleep(interval)

    except asyncio.CancelledError:
        print(f"🛑 Auto-poster for {target_channel} stopped.")
    except Exception as e:
        import traceback
        print("❌ Unexpected error in auto_poster:")
        traceback.print_exc()
        await asyncio.sleep(interval)
        asyncio.create_task(auto_poster(bot, target_channel, interval))

# ------------------ ᴀᴜᴛᴏ-ᴘᴏsᴛ ᴛᴏɢɢʟᴇ ------------------
@Client.on_message(filters.command("autopost")& is_admin)
async def autopost_status(client, message):
    
    status = "🟢 <b>ᴇɴᴀʙʟᴇᴅ</b>" if autopost_enabled else "🔴 <b>ᴅɪꜱᴀʙʟᴇᴅ</b>"
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔘 ᴛᴏɢɢʟᴇ ᴀᴜᴛᴏ-ᴘᴏsᴛ", callback_data="toggle_autopost")]])
    await message.reply_text(f"<b>ᴀᴜᴛᴏ-ᴘᴏsᴛ sᴛᴀᴛᴜs:</b> {status}", reply_markup=keyboard, parse_mode=ParseMode.HTML)


# ---------------- Callback for Auto-Post Toggle ----------------
@Client.on_callback_query(filters.regex("^toggle_autopost$"))
async def toggle_autopost_cb(client, cq):
    global autopost_enabled, autopost_task
    autopost_enabled = not autopost_enabled

    if autopost_enabled:
        autopost_task = asyncio.create_task(auto_poster(client, TARGET_CHANNEL, POST_INTERVAL))
        status = "🟢 <b>ᴇɴᴀʙʟᴇᴅ</b>"
    else:
        if autopost_task:
            autopost_task.cancel()
            autopost_task = None
        status = "🔴 <b>ᴅɪsᴀʙʟᴇᴅ</b>"

    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔘 ᴛᴏɢɢʟᴇ ᴀᴜᴛᴏ-ᴘᴏsᴛ", callback_data="toggle_autopost")]])
    await cq.message.edit_text(f"<b>ᴀᴜᴛᴏ-ᴘᴏsᴛ sᴛᴀᴛᴜs:</b> {status}", reply_markup=keyboard, parse_mode=ParseMode.HTML)
    await cq.answer("✅ sᴛᴀᴛᴜs ᴜᴘᴅᴀᴛᴇᴅ")
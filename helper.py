from pyrogram import Client, filters
from pyrogram.errors import UserNotParticipant, FloodWait
from pyrogram.enums import ChatMemberStatus, ParseMode, ChatAction
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta, timezone
import random, string, time, logging, os, re, asyncio, base64, urllib.parse, pytz, json,itertools
from database import *
from config import *
from plugins.route import *
from plugins.FORMAT import *
from shortzy import Shortzy
from config import *
import config
from datetime import datetime, timedelta
import pytz

# ---------------- COOLDOWN SYSTEM ----------------

user_access_log = {}  # user_id -> set of accessed payloads
IST = pytz.timezone("Asia/Kolkata")

# ---------- Helpers ----------
def encode(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode("utf-8")).decode("utf-8")

def decode(b64_text: str) -> str:
    return base64.urlsafe_b64decode(b64_text.encode("utf-8")).decode("utf-8")

async def admin_exist(user_id: int) -> bool:
    return bool(await admins_data.find_one({"_id": user_id}))

async def private_channel(client, channel_id: int) -> bool:
    chat = await client.get_chat(channel_id)
    return not chat.username

async def bot_is_admin(client, channel_id: int) -> bool:
    member = await client.get_chat_member(channel_id, client.me.id)
    return member.status in {ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR}

async def user_in_channel(client, user_id: int, channel_id: int, req_sub: bool) -> bool:
    try:
        member = await client.get_chat_member(channel_id, user_id)
        return member.status in {ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER}
    except UserNotParticipant:
        if req_sub and await private_channel(client, channel_id):
            return await reqSent_user_exist(channel_id, user_id)
        return False
    except:
        return False

async def is_userJoin(client, user_id: int, channel_id: int, REQFSUB: bool = False):
    try:
        member = await client.get_chat_member(channel_id, user_id)
        return member.status in {ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER}
    except UserNotParticipant:
        return False
    except:
        return False


async def check_admin(_, __, event):
    if isinstance(event, Message) and getattr(event, "from_user", None):uid = event.from_user.id
    elif isinstance(event, CallbackQuery) and getattr(event, "from_user", None):uid = event.from_user.id
    else:return False
    return uid == OWNER_ID or uid in ADMINS or await admin_exist(uid)

async def is_subscribed(_, client, m):
    uid = m.from_user.id
    if uid == OWNER_ID or await admin_exist(uid):
        return True

    channels = await get_all_channels()
    req_sub = await get_request_forcesub()

    for cid in channels or []:
        try:
            if not await user_in_channel(client, uid, cid, req_sub):
                return False
        except:
            if req_sub and await private_channel(client, cid):
                if not await reqSent_user_exist(cid, uid):
                    return False
            elif not await bot_is_admin(client, cid):
                return False
            else:
                return False
    return True

# ---------- Short Links ----------
async def get_short_link(long_url: str):
    shortener = await get_random_shortener()
    if not shortener:
        logging.warning("No shorteners set, returning raw link.")
        return long_url

    try:
        shortzy = Shortzy(api_key=shortener["key"], base_site=shortener["api"])
        return await shortzy.convert(long_url)
    except Exception as e:
        logging.error(f"Shortener failed ({shortener['api']}): {e}")
        return long_url

async def generate_verification(user_id: int, bot_username: str):
    token = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    long_link = f"https://t.me/{bot_username}?start=verify_{token}"
    # redirect_url = f"{REDIRECT_BASE}?token={encode_fernet(long_link)}"
    short_link = await get_short_link(long_link)

    await user_data.update_one( 
        {"_id": user_id},
        {"$set": {
            "verify_status": {
                "is_verified": False,
                "verified_time": 0,
                "verify_token": token,
                "link": long_link
            }
        }},
        upsert=True
    )
    # print(long_link)
    return token, short_link

async def handle_token_verification(client, message):
    user_id = message.from_user.id
    user = await user_data.find_one({"_id": user_id})
    if not user or "verify_status" not in user:
        return await message.reply("❗ Sᴛᴀʀᴛ ᴛʜᴇ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴ ᴘʀᴏᴄᴇss ғɪʀsᴛ. Usᴇ /start")

    verify_status = user["verify_status"]
    try:
        _, token = message.text.split("_", 1)
    except:
        return await message.reply("❗ Iɴᴠᴀʟɪᴅ ғᴏʀᴍᴀᴛ. Usᴇ /start verify_<token>")

    if verify_status.get("verify_token") != token:
        return await message.reply("⚠️ Tᴏᴋᴇɴ ᴍɪsᴍᴀᴛᴄʜ ᴏʀ ᴇxᴘɪʀᴇᴅ. Pʟᴇᴀsᴇ ʀᴇsᴛᴀʀᴛ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴ.")

    now = int(time.time())
    await user_data.update_one(
        {"_id": user_id},
        {"$set": {
            "verify_status.is_verified": True,
            "verify_status.verified_time": now
        }}
    )

    expiry = now + VERIFY_EXPIRE
    readable = datetime.fromtimestamp(expiry, tz=pytz.timezone("Asia/Kolkata")).strftime("%d-%b-%Y %I:%M %p")

    return await message.reply(
        f"✅ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴ sᴜᴄᴄᴇssғᴜʟ..!\n\n<b>⏳ ᴠᴀʟɪᴅ ᴛɪʟʟ:</b> <code>{readable}</code>"
    )

def parse_time_string(time_str: str) -> timedelta:
    days = hours = minutes = 0
    match = re.findall(r"(\d+)([dhm])", time_str.lower())
    for value, unit in match:
        value = int(value)
        if unit == "d": days += value
        elif unit == "h": hours += value
        elif unit == "m": minutes += value
    return timedelta(days=days, hours=hours, minutes=minutes)

# ---------- Referral ----------
async def handle_referral(user_id, cmd):
    if not await is_refer_enabled():
        return "<b>❌ ʀᴇғᴇʀʀᴀʟ ɪs ᴅɪsᴀʙʟᴇᴅ.</b>"
    
    ref_id = int(cmd.split("_")[1])
    if ref_id == user_id:return "<b>❌ ʏᴏᴜ ᴄᴀɴ'ᴛ ʀᴇғᴇʀ ʏᴏᴜʀsᴇʟғ.</b>"
    
    existing = await user_data.find_one({"_id": user_id})
    if existing:return "<b>❌ ʏᴏᴜ ᴀʀᴇ ᴀʟʀᴇᴀᴅʏ ɪɴ ᴛʜᴇ sʏsᴛᴇᴍ. ʀᴇғᴇʀʀᴀʟ ɴᴏᴛ ᴀʟʟᴏᴡᴇᴅ.</b>"

    await user_data.insert_one({"_id": user_id, "referred_by": ref_id})
    s = await settings_data.find_one({"_id": "bot_settings"}) or {}
    reward = s.get("referral_reward", "1d")  # default to 1 day if not set
    await user_data.update_one({"_id": ref_id}, {"$inc": {"referrals": 1}})
    await add_premium(ref_id, delta=parse_time_string(reward))
    return "<b>✅ ʀᴇғᴇʀʀᴀʟ sᴜᴄᴄᴇssꜰᴜʟ..!</b>"

async def check_free_access(uid, client, message, mention, file_id=None):
    try:
        s = await settings_data.find_one({"_id": "bot_settings"}) or {}
        if s.get("free_mode"):
            return True

        u = await user_data.find_one({"_id": uid}) or new_user(uid)
        if "_id" not in u:
            await user_data.insert_one(u)
        now_ts = int(time.time())

        # --- Premium check ---
        prem_exp = u.get("premium_expiry", 0)
        if u.get("premium") and (prem_exp == 0 or prem_exp > now_ts):
            return True
        if u.get("premium") and prem_exp <= now_ts and prem_exp != 0:
            await user_data.update_one({"_id": uid}, {"$set": {"premium": False, "premium_expiry": 0}})

        # --- Verification check ---
        v = u.get("verify_status", {})
        if v.get("is_verified") and (v.get("verified_time", 0) + VERIFY_EXPIRE > now_ts):
            return True
        if v.get("is_verified") and (v.get("verified_time", 0) + VERIFY_EXPIRE <= now_ts):
            await user_data.update_one(
                {"_id": uid},
                {"$set": {"verify_status.is_verified": False, "verify_status.verified_time": 0}}
            )

        # --- Referral + Tutorial link ---
        ref_link = f"https://t.me/{client.username}?start=ref_{uid}"
        share_url = f"https://telegram.me/share/url?url={ref_link}"
        tutorial_url = s.get("tutorial_url", "https://t.me/BotzGarage/10")  # fallback default
        referral_enabled = s.get("referral_mode", False)  # check if referral mode is on
        s = await settings_data.find_one({"_id": "bot_settings"}) or {}
        reward = s.get("referral_reward", "1d")  # default reward if not set
        readable_reward = reward.replace("d", " ᴅᴀʏ").replace("h", " ʜᴏᴜʀ").replace("m", " ᴍɪɴ")

        # --- Send verification UI ---
        wait_msg = await message.reply_text("» <b>ᴡᴀɪᴛ ᴀ sᴇᴄᴏɴᴅ ~×</b>", parse_mode=ParseMode.HTML)
        _, link = await generate_verification(uid, client.username)
        text = PREM_MSG.format(mention=mention)

        # Build buttons
        buttons = [
            [InlineKeyboardButton("• ᴠᴇʀɪғʏ ɴᴏᴡ", url=link),
             InlineKeyboardButton("ᴛᴜᴛᴏʀɪᴀʟ •", url=tutorial_url)],
            [InlineKeyboardButton("• ʙᴜʏ ᴘʀᴇᴍɪᴜᴍ •", callback_data="buy_premium")]
        ]

        # Add referral button only if referral mode enabled
        if referral_enabled:
            buttons.append([InlineKeyboardButton("💸 ɢᴇᴛ ᴘʀᴇᴍɪᴜᴍ ʙʏ ʀᴇꜰᴇʀʀɪɴɢ •", url=share_url)])

        await wait_msg.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode=ParseMode.HTML
        )
        return False

    except Exception as e:
        print(f"Error in check_free_access: {e}")
        return False


# ---------------- UTILITIES ----------------
def format_time(s: int) -> str:
    h, m = divmod(s, 3600)
    m, s = divmod(m, 60)
    return f"{h}ʜ {m}ᴍ {s}s" if h else f"{m}ᴍ {s}s" if m else f"{s}s"


def convert_time(seconds: int) -> str:
    h, m = divmod(seconds, 3600)
    m, s = divmod(m, 60)
    return f"{h}ʜ {m}ᴍ {s}s" if h else f"{m}ᴍ {s}s" if m else f"{s}s"


async def safe_delete(msg):
    try:await msg.delete()
    except:pass


# ---------------- AUTO DELETE MESSAGE ----------------
DEL_MSG = (
    "<b> » ᴄᴏᴘʏʀɪɢʜᴛ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ sᴏ...\n"
    "<blockquote>Yᴏᴜʀ ғɪʟᴇs ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ᴡɪᴛʜɪɴ "
    "<a href=\"https://t.me/{username}\">{time}</a>. "
    "Sᴏ ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜᴇᴍ ᴛᴏ ᴀɴʏ ᴏᴛʜᴇʀ ᴘʟᴀᴄᴇ ғᴏʀ ғᴜᴛᴜʀᴇ ᴀᴠᴀɪʟᴀʙɪʟɪᴛʏ.</blockquote></b>"
)


async def auto_delete(client, messages, warn=None, delay=600):
    """Delete messages safely after a delay"""
    try:
        await asyncio.sleep(delay)
        if not isinstance(messages, (list, tuple)):
            messages = [messages]

        for msg in messages:await safe_delete(msg)

        if warn:
            try:
                await warn.edit("<b>✅ ᴍᴇᴅɪᴀ ᴅᴇʟᴇᴛᴇᴅ</b>")
                await asyncio.sleep(2)
                await safe_delete(warn)
            except:pass
    except:pass


async def auto_del_notification(bot_username, msg, delay_time, transfer=None):
    """Send and update delete notification"""
    try:
        temp = await msg.reply_text(
            DEL_MSG.format(username=bot_username, time=convert_time(delay_time)),
            disable_web_page_preview=True,
        )

        await asyncio.sleep(delay_time)

        try:
            if transfer:
                link = f"https://t.me/{bot_username}?start={transfer}"
                button = [[
                    InlineKeyboardButton("♻️ Cʟɪᴄᴋ Hᴇʀᴇ", url=link),
                    InlineKeyboardButton("Cʟᴏsᴇ ✖️", callback_data="close")
                ]]
                await temp.edit_text(
                    text=(
                        "<b>🗑 Pʀᴇᴠɪᴏᴜs Mᴇssᴀɢᴇ ᴡᴀs Dᴇʟᴇᴛᴇᴅ\n"
                        f"<blockquote>Iғ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ɢᴇᴛ ᴛʜᴇ ғɪʟᴇs ᴀɢᴀɪɴ, "
                        f"ᴄʟɪᴄᴋ: [<a href={link}>♻️ Cʟɪᴄᴋ Hᴇʀᴇ</a>] ᴏʀ ᴄʟᴏsᴇ ᴛʜɪs ᴍᴇssᴀɢᴇ.</blockquote></b>"
                    ),
                    reply_markup=InlineKeyboardMarkup(button),
                    disable_web_page_preview=True,
                )
            else:await temp.edit_text("<b><blockquote>🗑 Pʀᴇᴠɪᴏᴜs Mᴇssᴀɢᴇ ᴡᴀs Dᴇʟᴇᴛᴇᴅ</blockquote></b>")
        except:await temp.edit_text("<b><blockquote>🗑 Pʀᴇᴠɪᴏᴜs Mᴇssᴀɢᴇ ᴡᴀs Dᴇʟᴇᴛᴇᴅ</blockquote></b>")

        await safe_delete(msg)
    except:await safe_delete(msg)


async def delete_message(msg, delay_time):
    try:
        await asyncio.sleep(delay_time)
        await safe_delete(msg)
    except:
        pass


# ---------------- MAIN COPY FUNCTION ----------------
async def copy_messages_from_link(client, m: Message, payload: str):
    asyncio.create_task(_copy_messages_worker(client, m, payload))

# ---------------- WORKER FUNCTION (OPTIMIZED + CUSTOM CHANNEL + PROGRESS + DB LOG + DEBUG PRINTS) ----------------
async def _copy_messages_worker(client, m: Message, payload: str, target_chat: int = None):
    import itertools, time, asyncio, math, base64
    from pyrogram.types import InputMediaPhoto, InputMediaVideo, InlineKeyboardMarkup, InlineKeyboardButton
    from pyrogram.enums import ChatAction, ParseMode
    from pyrogram.errors import FloodWait

    print("🔥 Worker started")
    print("User:", getattr(m.from_user, "id", None))
    print("Payload (encoded):", payload)

    user_id = getattr(m.from_user, "id", None)
    mention = getattr(m.from_user, "mention", "User")

    if not await check_free_access(user_id, client, m, mention):
        print("❌ Free access check failed")
        return

    if not target_chat:
        print("Looking up user's saved channel...")
        doc = await channel_data.find_one({"_id": user_id})
    else:
        print("Target chat specified:", target_chat)
        doc = None

    if doc and doc.get("channel_id"):
        target_chat = doc["channel_id"]
        print("Using saved channel:", target_chat)

    chat_id = target_chat if target_chat else m.chat.id
    print("Final chat_id:", chat_id)

    try:
        # --- Decode Payload ---
        try:
            print("Decoding payload...")
            decoded = base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)).decode()
            print("Payload decoded:", decoded)
        except Exception as e:
            print("❌ Payload decode FAILED:", e)
            return await m.reply_text("<b>❌ ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ</b>")

        ids, monitor_channel_id = [], None

        # get-- mode
        if decoded.startswith("get--"):
            print("Mode detected: get--")
            parts = [p for p in decoded.split("-") if p]
            print("Parts:", parts)
            if len(parts) < 3:
                print("❌ get-- format wrong")
                return await m.reply_text("<b>❌ ɪɴᴠᴀʟɪᴅ ғɪʟᴇ ʟɪɴᴋ</b>")

            monitor_channel_id = int(parts[1])
            if not str(monitor_channel_id).startswith("-100"):
                monitor_channel_id = -monitor_channel_id

            start, end = int(parts[2]), int(parts[3]) if len(parts) > 3 else int(parts[2])
            ids = list(range(min(start, end), max(start, end) + 1))

            print("Monitor channel:", monitor_channel_id)
            print("IDs:", ids)

        # get- mode
        elif decoded.startswith("get-"):
            print("Mode detected: get-")
            parts = decoded.split("-")[1:]
            print("Parts:", parts)

            if not parts:
                print("❌ Missing parts")
                return await m.reply_text("<b>❌ ɪɴᴠᴀʟɪᴅ ғɪʟᴇ ʟɪɴᴋ</b>")

            found_map = False
            for db_ch in DEFAULT_DB_CHANNEL_ID:
                abs_db_ch = abs(db_ch)
                try:
                    start = int(parts[0]) // abs_db_ch
                    end = int(parts[1]) // abs_db_ch if len(parts) > 1 else start
                    if start >= 1:
                        monitor_channel_id = db_ch
                        ids = list(range(min(start, end), max(start, end) + 1))
                        found_map = True
                        print("Mapped to DB channel:", db_ch)
                        print("IDs:", ids)
                        break
                except:
                    continue

            if not found_map:
                print("❌ Payload could not be mapped to channel")
                return await m.reply_text("<b>❌ ᴄᴀɴ'ᴛ ᴍᴀᴘ ᴘᴀʏʟᴏᴀᴅ</b>")

        await m.reply_chat_action(ChatAction.UPLOAD_DOCUMENT)

        print("Fetching settings...")
        s = await get_settings()
        protect = s.get("protect_content", False)
        auto_del = s.get("auto_delete_on", False)
        auto_time = s.get("auto_delete", 600)
        caption_mode = s.get("caption_mode", "original")
        custom_caption = s.get("custom_caption", "")
        send_mode = s.get("media_send_mode", "group")
        reply_btn_enabled = s.get("copy_reply_btn", True)
        custom_btn = s.get("custom_btn", {})
        MAX_MEDIA_GROUP = 10

        print("Settings loaded:", s)

        total_files = len(ids)
        print("Total files to send:", total_files)

        progress_msg = await m.reply_text(
            f"📊 Preparing to send {total_files} files...",
            disable_web_page_preview=True
        )

        sent_count = 0

        # --- FETCH LOOP ---
        for i in range(0, len(ids), 100):
            print(f"Batch: {i}-{i+100}")

            for db_ch in MONITOR_CHANNELS:
                print("Fetching from db channel:", db_ch)

                try:
                    msgs = await client.get_messages(db_ch, ids[i:i+100])
                except Exception as e:
                    print("❌ Error in get_messages:", e)
                    await asyncio.sleep(0.1)
                    continue

                msgs = [msg for msg in msgs if msg and not getattr(msg, "service", None)]
                print("Fetched messages:", len(msgs))

                if not msgs:
                    print("⚠️ No messages found in this batch")
                    continue

                # --- SEND LOOP ---
                for msg in msgs:
                    sent_count += 1
                    print(f"Sending message #{sent_count} / {total_files}")

                    try:
                        await msg.copy(
                            chat_id,
                            protect_content=protect,
                            parse_mode=ParseMode.HTML
                        )
                    except FloodWait as e:
                        print("⏳ FloodWait:", e.value)
                        await asyncio.sleep(e.value)
                    except Exception as e:
                        print("❌ Error sending message:", e)

                    # Update progress
                    if sent_count % 50 == 0 or sent_count == total_files:
                        progress = math.floor((sent_count / total_files) * 100)
                        print("Progress:", progress, "%")
                        try:
                            await progress_msg.edit(f"📊 {progress}% ({sent_count}/{total_files})")
                        except:
                            pass

        print("🎉 All messages processed")

        # AUTO DELETE
        if auto_del and not target_chat:
            print("Auto-delete enabled. Scheduling...")
            asyncio.create_task(auto_delete(client, sent=[], delay=auto_time))

    except Exception as e:
        print("🔥 FATAL ERROR:", e)
        await m.reply_text("<b>❌ Something went wrong</b>")


async def get_video_info(video_path: str):
    try:
        process = await asyncio.create_subprocess_exec(
            "ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams",
            video_path, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL
        )
        stdout, _ = await process.communicate()
        if process.returncode == 0:
            data = json.loads(stdout.decode())
            video_stream = next((s for s in data.get('streams', []) if s.get('codec_type') == 'video'), None)
            if video_stream:
                duration = float(data.get('format', {}).get('duration', 0))
                width = int(video_stream.get('width', 0))
                height = int(video_stream.get('height', 0))
                return {'duration': int(duration), 'width': width, 'height': height}
        return {'duration': 0, 'width': 0, 'height': 0}
    except Exception as e:
        logging.error(f"Video info error: {e}")
        return {'duration': 0, 'width': 0, 'height': 0}


async def increment_stat(stat_name):
    """Increment bot stats for each file type."""
    stats = await settings_data.find_one({"_id": "bot_stats"}) or {}
    stats[stat_name] = stats.get(stat_name, 0) + 1
    await settings_data.update_one({"_id": "bot_stats"}, {"$set": stats}, upsert=True)

# ---------------- Pyrogram Filters ----------------
is_admin = filters.create(check_admin)
subscribed = filters.create(is_subscribed)

@Client.on_message(~is_admin & filters.command(ADMIN_CMD))
async def admin_block(client, message):
    await message.reply_text("<blockquote><b>💀 ᴀᴅᴍɪɴ ᴏɴʟʏ..!</b></blockquote>",parse_mode=ParseMode.HTML,message_effect_id=5046589136895476101)
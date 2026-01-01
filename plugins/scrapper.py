import logging, os, asyncio, base64, motor.motor_asyncio
from pyrogram import Client, filters, enums
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import FloodWait
from config import *
from helper import *

logging.basicConfig(level=logging.INFO)

class dbhandler:
    def __init__(self, uri, name):
        self.client = motor.motor_asyncio.AsyncIOMotorClient(uri)
        self.db = self.client[name]
        self.users = self.db['users']
        self.misc = self.db['misc']
        self.header = self.db['header']
        self.footer = self.db['footer']
        self.watermark = self.db['watermark']

    async def set_session(self, uid, session): await self.users.update_one({'_id': uid},{'$set':{'session': session}}, upsert=True)
    async def get_session(self, uid): user = await self.users.find_one({'_id': uid}); return user.get('session') if user else None
    async def get_header(self, uid): doc = await self.header.find_one({'_id': uid}); return doc['text'] if doc else ""
    async def get_footer(self, uid): doc = await self.footer.find_one({'_id': uid}); return doc['text'] if doc else ""
    async def set_header(self, uid, txt): await self.header.update_one({'_id': uid},{'$set':{'text': txt}}, upsert=True)
    async def set_footer(self, uid, txt): await self.footer.update_one({'_id': uid},{'$set':{'text': txt}}, upsert=True)
    async def set_scrapper(self, val: bool): await self.misc.update_one({'_id':'scrapper'},{'$set':{'enabled': val}}, upsert=True)
    async def get_scrapper(self): doc = await self.misc.find_one({'_id':'scrapper'}); return doc.get('enabled', False) if doc else False
    async def set_watermark(self, uid: int, text: str):await self.watermark.update_one({'_id': uid}, {'$set': {'text': text}}, upsert=True)
    async def get_watermark(self, uid: int):
        doc = await self.watermark.find_one({'_id': uid})
        if doc:return doc.get('text', "")
        global_doc = await self.watermark.find_one({'_id': 'global'})
        return global_doc.get('text', "") if global_doc else ""
    async def set_global_watermark(self, text: str):await self.watermark.update_one({'_id': 'global'}, {'$set': {'text': text}}, upsert=True)
    async def get_global_watermark(self):
        doc = await self.watermark.find_one({'_id': 'global'})
        return doc.get('text', "") if doc else ""

db = dbhandler(DB_URI, DB_NAME)

MAX_RETRIES = 5
RETRY_DELAY = 5
CHANNEL_ID = -1002757076279
CUSTOM_CAPTION = "ʙʏ <a href='https://t.me/bhookibhabhi'>ᴍʀ ᴊʜᴀᴘʟᴜ 👑</a>"

def encode(data:str)->str:
    return base64.urlsafe_b64encode(data.encode("utf-8")).decode("utf-8").strip("=")

async def send_retry(func,*args,**kwargs):
    for _ in range(MAX_RETRIES):
        try: return await func(*args,**kwargs)
        except FloodWait as e: await asyncio.sleep(e.value+1)
        except: await asyncio.sleep(RETRY_DELAY)
    return None

def msg_type(msg:Message):
    if msg.photo: return "photo"
    if msg.video: return "video"
    if msg.audio: return "audio"
    if msg.document: return "document"
    if msg.animation: return "animation"
    if msg.text: return "text"
    return None

from helper import is_admin
async def get_channel_name(client, channel_id):
    try:
        chat = await client.get_chat(channel_id)
        title = chat.title or "Unknown"
        uname = f"@{chat.username}" if chat.username else ""
        return f"{title} ({uname})"
    except:return "❌ Invalid Channel"

@Client.on_message(filters.command("scrapper") & is_admin)
@Client.on_callback_query(filters.regex("^toggle_scrapper$|^set_channel$|^set_caption$"))
async def scrapper_cmd(client, update):
    is_cb = hasattr(update,"data")
    data = getattr(update,"data","")

    if data=="toggle_scrapper":
        cur = await db.get_scrapper()
        await db.set_scrapper(not cur)
    elif data=="set_channel":
        msg = await client.ask(update.from_user.id,"<b>sᴇɴᴅ ᴛᴀʀɢᴇᴛ ᴄʜᴀɴɴᴇʟ ɪᴅ:</b>",timeout=120)
        global CHANNEL_ID
        if msg.text.isdigit() or msg.text.startswith("-100"): CHANNEL_ID=int(msg.text); await msg.reply(f"<b>✅ ᴄʜᴀɴɴᴇʟ ɪᴅ sᴇᴛ ᴛᴏ: {CHANNEL_ID}</b>")
        else: await msg.reply("<b>❌ ɪɴᴠᴀʟɪᴅ ᴄʜᴀɴɴᴇʟ ɪᴅ</b>")
    elif data=="set_caption":
        msg = await client.ask(update.from_user.id,"<b>sᴇɴᴅ ᴄᴜsᴛᴏᴍ ᴄᴀᴘᴛɪᴏɴ (send ᴄᴀɴᴄᴇʟʟᴇᴅ to cancel):</b>",timeout=300)
        global CUSTOM_CAPTION
        if msg.text.lower()!="ᴄᴀɴᴄᴇʟʟᴇᴅ": CUSTOM_CAPTION=msg.text; await msg.reply("<b>✅ ᴄᴜsᴛᴏᴍ ᴄᴀᴘᴛɪᴏɴ ᴜᴘᴅᴀᴛᴇᴅ</b>")
        else: await msg.reply("<b>ᴄᴀɴᴄᴇʟʟᴇᴅ</b>")

    status = "🟢 <b>ᴇɴᴀʙʟᴇᴅ</b>" if await db.get_scrapper() else "🔴 <b>ᴅɪꜱᴀʙʟᴇᴅ</b>"
    channel_info = await get_channel_name(client, CHANNEL_ID)
    btn = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ ᴅɪꜱᴀʙʟᴇ" if status.startswith("🟢") else "🚀 ᴇɴᴀʙʟᴇ",callback_data="toggle_scrapper")],
        [InlineKeyboardButton("🛠 sᴇᴛ ᴄʜᴀɴɴᴇʟ ɪᴅ",callback_data="set_channel"),
         InlineKeyboardButton("✏️ sᴇᴛ ᴄᴀᴘᴛɪᴏɴ",callback_data="set_caption")]
    ])
    txt = (
        f"<b>⚙️ sᴄʀᴀᴘᴘᴇʀ ᴍᴏᴅᴜʟᴇ</b>\n\n"
        f"• sᴇɴᴅ ᴀ ʙᴏᴛ ʟɪɴᴋ ʟɪᴋᴇ:\n<code>https://t.me/botusername?start=abc123</code>\n\n"
        f"• ɪ'ʟʟ ꜰᴇᴛᴄʜ & ᴜᴘʟᴏᴀᴅ ᴀʟʟ ᴍᴇᴅɪᴀ ꜰʀᴏᴍ ᴛʜᴀᴛ ʙᴏᴛ.\n\n"
        f"🌐 sᴛᴀᴛᴜs: {status}\n"
        f"<b>📡 ᴄᴜʀʀᴇɴᴛ ᴄʜᴀɴɴᴇʟ:</b>\n"
        f"{channel_info} | ɪᴅ: <code>{CHANNEL_ID}</code>\n"
        f"<b>ᴄᴜsᴛᴏᴍ ᴄᴀᴘᴛɪᴏɴ:</b> {CUSTOM_CAPTION}\n\n"
        f"<b>» ʙʏ <a href='https://t.me/bhookibhabhi'>ᴍʀ ᴊʜᴀᴘʟᴜ 👑</a></b>"
    )
    if is_cb: await update.message.edit_text(txt,parse_mode=enums.ParseMode.HTML,reply_markup=btn); await update.answer("✅ sᴄʀᴀᴘᴘᴇʀ ᴜᴘᴅᴀᴛᴇᴅ")
    else: await update.reply_text(txt,parse_mode=enums.ParseMode.HTML,reply_markup=btn)

@Client.on_message(filters.private & is_admin & filters.command('logout'))
async def logout(client,message):
    await db.set_session(message.from_user.id,None)
    await message.reply("<b>✅ ʟᴏɢᴏᴜᴛ sᴜᴄᴄᴇssғᴜʟʟʏ</b>",parse_mode=enums.ParseMode.HTML)

@Client.on_message(filters.private & is_admin & filters.command('setsession'))
async def set_session(client,message):
    ses = await db.get_session(message.from_user.id)
    if ses: return await message.reply("<b>ᴀʟʀᴇᴀᴅʏ ʟᴏɢɢᴇᴅ ɪɴ. /ʟᴏɢᴏᴜᴛ ғɪʀsᴛ</b>",parse_mode=enums.ParseMode.HTML)
    msg = await client.ask(message.from_user.id,"<b>📝 sᴇɴᴅ sᴇssɪᴏɴ sᴛʀɪɴɢ (/ᴄᴀɴᴄᴇʟʟᴇᴅ ᴛᴏ ᴄᴀɴᴄᴇʟ)</b>",timeout=300)
    if msg.text.lower()=="ᴄᴀɴᴄᴇʟʟᴇᴅ": return await msg.reply("<b>ᴄᴀɴᴄᴇʟʟᴇᴅ</b>",parse_mode=enums.ParseMode.HTML)
    try:
        tmp = Client(":memory:",session_string=msg.text,api_id=API_ID,api_hash=API_HASH)
        await tmp.connect()
        me = await tmp.get_me()
        await tmp.disconnect()
        await db.set_session(message.from_user.id,msg.text)
        await msg.reply(f"<b>✅ sᴇssɪᴏɴ sᴇᴛ!\n👤 {me.first_name}\n🆔 {me.id}</b>",parse_mode=enums.ParseMode.HTML)
    except Exception as e: await msg.reply(f"<b>❌ ɪɴᴠᴀʟɪᴅ sᴇssɪᴏɴ: {e}</b>",parse_mode=enums.ParseMode.HTML)

@Client.on_message(filters.private & is_admin & ~filters.command(commands))
async def fetch_upload(client,message):
    if not await db.get_scrapper(): return

    link = next((w for w in (message.text or message.caption or "").split() if "https://t.me/" in w and "?start=" in w), None)
    if not link: return

    bot,start = link.split("?start=")[0].split("/")[-1], link.split("?start=")[1]
    ses = await db.get_session(message.from_user.id)
    if not ses: return await send_retry(message.reply_text,"<b>ʏᴏᴜ ɴᴇᴇᴅ ᴛᴏ /sᴇᴛsᴇssɪᴏɴ ғɪʀsᴛ</b>",parse_mode=enums.ParseMode.HTML)

    acc = Client("restricted",session_string=ses,api_id=API_ID,api_hash=API_HASH)
    await acc.start()
    sent = await send_retry(acc.send_message,bot,f"/start {start}")
    await asyncio.sleep(20)  # wait for bot to respond

    msgs = [m async for m in acc.get_chat_history(bot,limit=100) if m.date>sent.date]
    if not msgs: await send_retry(message.reply_text,"<b>ɴᴏ ᴍsɢ ʀᴇᴄᴇɪᴠᴇᴅ</b>",parse_mode=enums.ParseMode.HTML); await acc.stop(); return

    processed,final=set(),[]
    for m in msgs:
        if m.media_group_id and m.media_group_id not in processed:
            grp=sorted([g for g in msgs if g.media_group_id==m.media_group_id],key=lambda x:x.id)
            final.extend(grp); processed.add(m.media_group_id)
        elif not m.media_group_id: final.append(m)

    uploaded,ids=[],[]
    for m in final:
        typ=msg_type(m)
        if not typ: continue
        db_msg = await process_upload(client,acc,typ,m)
        if db_msg: uploaded.append(f"https://t.me/c/{abs(CHANNEL_ID)}/{db_msg.id}"); ids.append(db_msg.id)

    if uploaded:
        string=f"get-{ids[0]*abs(CHANNEL_ID)}-{ids[-1]*abs(CHANNEL_ID)}" if len(ids)>1 else f"get-{ids[0]*abs(CHANNEL_ID)}"
        link=f"https://t.me/{client.username}?start={encode(string)}"
        hdr, ftr = await db.get_header(message.from_user.id), await db.get_footer(message.from_user.id)
        txt=f"<b>{hdr}\n\nʜᴇʀᴇ ɪs ʏᴏᴜʀ ʟɪɴᴋ \n\n{link}\n\n{ftr}</b>"
        btn=InlineKeyboardMarkup([[InlineKeyboardButton("🔗 sʜᴀʀᴇ ʟɪɴᴋ",url=f'https://telegram.me/share/url?url={link}')]])
        await send_retry(message.reply_text,txt,reply_markup=btn,parse_mode=enums.ParseMode.HTML)

    await acc.stop()

async def process_upload(client,acc,typ,msg):
    temp=None; db_msg=None
    try:
        if typ in ["photo","video","audio","document","animation"]: temp = await acc.download_media(getattr(msg,typ))
        if typ=="photo": db_msg=await send_retry(client.send_photo,CHANNEL_ID,temp,caption=CUSTOM_CAPTION,parse_mode=enums.ParseMode.HTML)
        elif typ=="video":
            thumb=f"{temp}_thumb.jpg"; gen_thumb=await generate_thumbnail(temp,thumb)
            info=await get_video_info(temp)
            db_msg=await send_retry(client.send_video,CHANNEL_ID,temp,caption=CUSTOM_CAPTION,duration=info['duration'],width=info['width'],height=info['height'],thumb=gen_thumb)
        elif typ=="audio": db_msg=await send_retry(client.send_audio,CHANNEL_ID,temp,caption=CUSTOM_CAPTION,duration=msg.audio.duration,performer=msg.audio.performer,title=msg.audio.title)
        elif typ=="document": db_msg=await send_retry(client.send_document,CHANNEL_ID,temp,caption=CUSTOM_CAPTION)
        elif typ=="animation": thumb=f"{temp}_thumb.jpg"; gen_thumb=await generate_thumbnail(temp,thumb); db_msg=await send_retry(client.send_animation,CHANNEL_ID,temp,caption=CUSTOM_CAPTION,thumb=gen_thumb)
        elif typ=="text": db_msg=await send_retry(client.send_message,CHANNEL_ID,msg.text,parse_mode=enums.ParseMode.HTML)
    except Exception as e: logging.exception(f"failed processing: {e}")
    finally:
        if temp and os.path.exists(temp): os.remove(temp)
    return db_msg

from pyrogram.enums import ParseMode

@Client.on_message(is_admin & filters.command('layout'))
async def layout_menu(client: Client, message: Message):
    header = await db.get_header(message.from_user.id) or "❌ <i>ɴᴏᴛ sᴇᴛ</i>"
    footer = await db.get_footer(message.from_user.id) or "❌ <i>ɴᴏᴛ sᴇᴛ</i>"
    watermark = await db.get_watermark(message.from_user.id) or "❌ <i>ɴᴏᴛ sᴇᴛ</i>"

    display = (
        f"🔝 <b>ʜᴇᴀᴅᴇʀ:</b>\n{header}\n\n"
        f"🔚 <b>ғᴏᴏᴛᴇʀ:</b>\n{footer}\n\n"
        f"💧 <b>ᴡᴀᴛᴇʀᴍᴀʀᴋ:</b>\n{watermark}"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ sᴇᴛ ʜᴇᴀᴅᴇʀ", callback_data="set_header"),
         InlineKeyboardButton("🛠 ᴇᴅɪᴛ ʜᴇᴀᴅᴇʀ", callback_data="edit_header"),
         InlineKeyboardButton("👀 ᴠɪᴇᴡ ʜᴇᴀᴅᴇʀ", callback_data="view_header")],
        [InlineKeyboardButton("✏️ sᴇᴛ ғᴏᴏᴛᴇʀ", callback_data="set_footer"),
         InlineKeyboardButton("🛠 ᴇᴅɪᴛ ғᴏᴏᴛᴇʀ", callback_data="edit_footer"),
         InlineKeyboardButton("👀 ᴠɪᴇᴡ ғᴏᴏᴛᴇʀ", callback_data="view_footer")],
        [InlineKeyboardButton("💧 sᴇᴛ ᴡᴀᴛᴇʀᴍᴀʀᴋ", callback_data="set_watermark"),
         InlineKeyboardButton("🛠 ᴇᴅɪᴛ ᴡᴀᴛᴇʀᴍᴀʀᴋ", callback_data="edit_watermark"),
         InlineKeyboardButton("👀 ᴠɪᴇᴡ ᴡᴀᴛᴇʀᴍᴀʀᴋ", callback_data="view_watermark")],
        [InlineKeyboardButton("🗑️ ʀᴇᴍᴏᴠᴇ ʜᴇᴀᴅᴇʀ", callback_data="remove_header"),
         InlineKeyboardButton("🗑️ ʀᴇᴍᴏᴠᴇ ғᴏᴏᴛᴇʀ", callback_data="remove_footer"),
         InlineKeyboardButton("🗑️ ʀᴇᴍᴏᴠᴇ ᴡᴀᴛᴇʀᴍᴀʀᴋ", callback_data="remove_watermark")]
    ])
    await message.reply_text(display, reply_markup=keyboard, parse_mode=ParseMode.HTML)


async def handle_set_edit(client, cq, field: str, edit=False):
    """Handles both setting and editing of header/footer/watermark"""
    current = await getattr(db, f"get_{field}")(cq.from_user.id) if edit else None
    label = field.replace("_", " ")
    prompt = (
        f"📝 sᴇɴᴅ ʏᴏᴜʀ ɴᴇᴡ {label} ᴛᴇxᴛ (HTML allowed):"
        if not edit
        else f"🛠 ᴄᴜʀʀᴇɴᴛ {label}:\n\n{current}\n\nsᴇɴᴅ ᴜᴘᴅᴀᴛᴇᴅ ᴛᴇxᴛ."
    )

    await cq.message.edit_text(prompt, parse_mode=ParseMode.HTML)
    try:
        msg = await client.listen(cq.from_user.id, timeout=300)
        if msg.text.lower() == "/cancel":
            return await msg.reply_text("❌ ᴄᴀɴᴄᴇʟʟᴇᴅ")

        await getattr(db, f"set_{field}")(cq.from_user.id, msg.text)
        await msg.reply_text(
            f"✅ {label} ᴜᴘᴅᴀᴛᴇᴅ sᴜᴄᴄᴇssғᴜʟʟʏ\n\n{msg.text}",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await client.send_message(cq.from_user.id, f"❌ ᴇʀʀᴏʀ: {e}")


async def handle_view(client, cq, field: str):
    text = await getattr(db, f"get_{field}")(cq.from_user.id)
    if not text:
        return await cq.message.edit_text(f"❌ ɴᴏ {field} ɪs ᴄᴜʀʀᴇɴᴛʟʏ sᴇᴛ")
    label = field.replace("_", " ")
    await cq.message.edit_text(
        f"🔹 ᴄᴜʀʀᴇɴᴛ {label}:\n\n{text}\n\n<b>ʟᴇɴɢᴛʜ:</b> {len(text)} ᴄʜᴀʀs",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ ʙᴀᴄᴋ", callback_data="layout_menu")]
        ])
    )


async def handle_remove(client, cq, field: str):
    label = field.replace("_", " ")
    await cq.message.edit_text(
        f"⚠️ ʀᴇᴍᴏᴠᴇ ᴄᴜʀʀᴇɴᴛ {label}?",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ ʏᴇs", callback_data=f"confirm_remove_{field}")],
            [InlineKeyboardButton("❌ ᴄᴀɴᴄᴇʟ", callback_data="layout_menu")]
        ])
    )


async def handle_confirm_remove(client, cq, field: str):
    success = await getattr(db, f"deactivate_{field}")(cq.from_user.id)
    msg = f"✅ {field} ʀᴇᴍᴏᴠᴇᴅ" if success else f"❌ ғᴀɪʟᴇᴅ ᴛᴏ ʀᴇᴍᴏᴠᴇ {field}"
    await cq.message.edit_text(
        msg,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ ʙᴀᴄᴋ", callback_data="layout_menu")]
        ])
    )


@Client.on_callback_query(filters.regex("^(set|edit|view|remove|confirm_remove)_(header|footer|watermark)$|layout_menu"))
async def callback_handler(client: Client, cq):
    if cq.data == "layout_menu":
        await layout_menu(client, cq.message)
        return

    parts = cq.data.split("_", 1)
    if len(parts) == 2:
        action, field = parts
        if action in ["set", "edit"]:
            await handle_set_edit(client, cq, field, edit=(action == "edit"))
        elif action == "view":
            await handle_view(client, cq, field)
        elif action == "remove":
            await handle_remove(client, cq, field)
        elif action == "confirm_remove":
            await handle_confirm_remove(client, cq, field)

# from plugins.scrapper import db
async def generate_thumbnail(video_path: str, output_path: str, user_id: int, time_position: int = 10) -> str:
    try:
        watermark_text = await db.get_watermark(user_id) or "@BhookiBhabhi"
        watermark_filter = (
            f"scale=480:-1,"
            f"drawtext=text='{watermark_text}':fontcolor=white:fontsize=35:"
            f"x=(w-tw)/2:y=(h-th)/2:shadowcolor=black:shadowx=2:shadowy=2:borderw=1:bordercolor=black"
        )
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "panic",
            "-ss", str(time_position), "-i", video_path,
            "-vframes", "1", "-vf", watermark_filter,
            "-q:v", "1", "-pix_fmt", "yuv420p", "-compression_level", "0",
            output_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        try:
            await asyncio.wait_for(process.communicate(), timeout=15)
        except asyncio.TimeoutError:
            process.kill()
            return None
        if process.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            return output_path
        return None
    except Exception as e:
        logging.warning(f"Thumbnail generation failed: {e}")
        return None
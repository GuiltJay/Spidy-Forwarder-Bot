import os
import aiohttp
import asyncio
from io import BytesIO
from zipfile import ZipFile
from PIL import Image
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# -------------------------- CONFIG --------------------------
DOWNLOAD_PATH = "downloads"
API_URL = "https://revolutionary-cybil-rkktgbot-18dbb7a6.koyeb.app/hmanga"
THUMB_URL = "https://i.ibb.co/7dgKTmLL/image.jpg"  # Thumbnail image

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/141.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Connection": "keep-alive",
}

cookies = {
    "cf_clearance": "Sx.SnaErLpziwmTOfQuPiny8QevedvPf7Kt0k8YGXfI-1759639139-1.2.1.1-1qeLx1SqU7leR.k8TqsrA...",
    "sessionid": "sm560brt3ngij2rze5hebfj0h2kmhlka",
    "csrftoken": "C1TpYL7yPFvfYkOOJsu3bBvjdyRaxr2V",
}

# -------------------------- /hmanga command --------------------------
@Client.on_message(filters.command("hmanga"))
async def hmanga(client, message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /hmanga <nhentai link>")

    url = message.command[1]
    api_url = f"{API_URL}?url={url}"
    status_msg = await message.reply_text("⏳ ғᴇᴛᴄʜɪɴɢ ɢᴀʟʟᴇʀʏ ᴅᴇᴛᴀɪʟs...")

    async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
        async with session.get(api_url) as resp:
            if resp.status != 200:
                return await status_msg.edit_text(f"❌ ғᴀɪʟᴇᴅ ᴛᴏ ғᴇᴛᴄʜ ({resp.status})")
            data = await resp.json()

    if "error" in data:
        return await status_msg.edit_text(f"❌ ᴇʀʀᴏʀ: {data['error']}")

    # Extract details
    cover = data.get("cover")
    title = data.get("title", "Unknown Title")
    gid = str(data.get("gallery_id", "N/A"))
    tags = ", ".join(data.get("tags", [])) or "N/A"
    artists = ", ".join(data.get("artists", [])) or "N/A"
    languages = ", ".join(data.get("languages", [])) or "N/A"
    categories = ", ".join(data.get("categories", [])) or "N/A"
    pages = data.get("pages", "N/A")
    uploaded = data.get("uploaded", "N/A")

    caption = (
        f"<b>» ᴛɪᴛʟᴇ:</b> {title}\n"
        f"<b>» ɢᴀʟʟᴇʀʏ ɪᴅ:</b> {gid}\n"
        f"<b>» ᴛᴀɢs:</b> {tags}\n"
        f"<b>» ᴀʀᴛɪsᴛs:</b> {artists}\n"
        f"<b>» ʟᴀɴɢᴜᴀɢᴇs:</b> {languages}\n"
        f"<b>» ᴄᴀᴛᴇɢᴏʀɪᴇs:</b> {categories}\n"
        f"<b>» ᴘᴀɢᴇs:</b> {pages}\n"
        f"<b>» ᴜᴘʟᴏᴀᴅᴇᴅ:</b> {uploaded}\n"
    )

    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("📦 ᴅᴏᴡɴʟᴏᴀᴅ ᴢɪᴘ", callback_data=f"zip|{gid}")]]
    )

    await status_msg.delete()
    await message.reply_photo(cover, caption=caption, reply_markup=keyboard)


# -------------------------- ZIP generation callback --------------------------
@Client.on_callback_query(filters.regex("^zip\\|"))
async def pdf_callback(client, query):
    _, gid = query.data.split("|")
    await query.answer("⏳ ᴘʀᴇᴘᴀʀɪɴɢ ᴘᴅꜰ...", show_alert=False)
    progress = await query.message.reply_text("📥 ᴅᴏᴡɴʟᴏᴀᴅɪɴɢ ɪᴍᴀɢᴇs, ᴘʟᴇᴀsᴇ ᴡᴀɪᴛ...")

    # Fetch gallery data
    api_url = f"{API_URL}?url=https://nhentai.net/g/{gid}/"
    async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
        async with session.get(api_url) as resp:
            if resp.status != 200:
                return await progress.edit_text("❌ ғᴀɪʟᴇᴅ ᴛᴏ ʀᴇғᴇᴛᴄʜ ᴅᴀᴛᴀ.")
            data = await resp.json()

    image_links = list(dict.fromkeys(data.get("image_links", [])))
    if not image_links:
        return await progress.edit_text("❌ ɴᴏ ɪᴍᴀɢᴇs ғᴏᴜɴᴅ.")

    # Clean up URLs
    image_links = [
        link.replace("hiips://", "https://")
            .replace("nheniai.nei", "nhentai.net")
            .replace("i.jpg", ".jpg")
            .replace("i.webp", ".webp")
        for link in image_links
    ]

    os.makedirs(DOWNLOAD_PATH, exist_ok=True)
    safe_title = data.get("title", "Unknown").replace("/", "_").replace("\\", "_")
    pdf_filename = f"HF - {gid} {safe_title}.pdf"
    pdf_path = os.path.join(DOWNLOAD_PATH, pdf_filename)

    # Download and convert to image objects
    images = []

    async def fetch_img(url, session):
        try:
            async with session.get(url) as r:
                r.raise_for_status()
                img = Image.open(BytesIO(await r.read())).convert("RGB")
                return img
        except Exception as e:
            print(f"[❌] Failed to fetch {url}: {e}")
            return None

    async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
        tasks = [fetch_img(url, session) for url in image_links]
        results = await asyncio.gather(*tasks)

    # Filter valid images
    images = [img for img in results if img]

    if not images:
        return await progress.edit_text("❌ Fᴀɪʟᴇᴅ ᴛᴏ ᴄᴏɴᴠᴇʀᴛ ɪᴍᴀɢᴇꜱ.")

    # Save images as a single PDF
    try:
        images[0].save(pdf_path, save_all=True, append_images=images[1:])
    except Exception as e:
        return await progress.edit_text(f"❌ Fᴀɪʟᴇᴅ ᴛᴏ sᴀᴠᴇ PDF: {e}")

    # Get thumbnail
    thumb = None
    async with aiohttp.ClientSession() as session:
        async with session.get(THUMB_URL) as r:
            if r.status == 200:
                thumb = BytesIO(await r.read())

    # Send PDF
    await client.send_document(
        query.message.chat.id,
        pdf_path,
        caption=f"<b>HF - {gid} {data.get('title','')}</b>",
        thumb=thumb
    )

    await progress.delete()
    os.remove(pdf_path)

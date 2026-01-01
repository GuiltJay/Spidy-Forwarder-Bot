import os
import logging
from dotenv import load_dotenv

# ------------------ Load Environment ------------------
load_dotenv()  # Load .env variables

# ------------------ Bot API ------------------
API_ID = int(os.getenv("API_ID", ))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# ------------------ Database ------------------
DB_URI = os.getenv("DATABASE_URL", "")
DB_NAME = os.getenv("DATABASE_NAME", "previewd")

# ------------------ Core Settings ------------------
PORT = int(os.getenv("PORT", 8080))
REDIRECT_BASE = ""
OWNER_ID = int(os.getenv("OWNER_ID", ))
ADMINS = [OWNER_ID, ]  # secondary owner
TG_BOT_WORKERS = int(os.getenv("TG_BOT_WORKERS", 4))
VERIFY_EXPIRE = 12 * 3600  # 12 hours
DEFAULT_DB_CHANNEL_ID = [] # your db channel id
MONITOR_CHANNELS = []  # DB channel(s)
waiting_timer_status = False  # toggleable via command
# ------------------ Referral System ------------------
REFERRAL_REWARD_DAYS = 1

# ------------------ Pictures ------------------
PICS = os.getenv(
    "PICS",
    "https://telegra.ph/file/5094c60f1122bbae9b3d9.jpg https://telegra.ph/file/463501fe337f02dc034ba.jpg "
    "https://telegra.ph/file/ad3486519fd59f73f7f46.jpg https://telegra.ph/file/8d4867e3d7d8e8db70f73.jpg "
    "https://telegra.ph/file/3b8897b58d83a512a56ac.jpg https://telegra.ph/file/11115f9a5c035e2d90bd8.jpg "
    "https://telegra.ph/file/a292bc4b99f9a1854f6d7.jpg https://telegra.ph/file/94aac0f8141dc44eadfc6.jpg "
    "https://telegra.ph/file/1f8d855fb7a70b4fcaf68.jpg https://telegra.ph/file/849b567f8072117353c5c.jpg "
    "https://telegra.ph/file/e8555407480d52ac1a6b7.jpg https://telegra.ph/file/2a301e221bf3c800bb48c.jpg "
    "https://telegra.ph/file/faefbf4a710eb05647d9c.jpg https://telegra.ph/file/6219c9d5edbeecfd3a45e.jpg "
    "https://telegra.ph/file/db1f952a28b0aa53bedb1.jpg https://telegra.ph/file/32797f53236187e9f5e1f.jpg "
    "https://telegra.ph/file/f1038a205b9db5018f1aa.jpg https://telegra.ph/file/88fb9950df687ff6caa58.jpg "
    "https://telegra.ph/file/63855c358fdd9a02c717c.jpg https://telegra.ph/file/34fb4b74d70bfc2e9d59c.jpg "
    "https://telegra.ph/file/e92c0b6efb0a77b316e04.jpg https://telegra.ph/file/2f3adfb321584ad39fd15.jpg"
).split()

FORCE_PIC = os.getenv("FORCE_PIC", "https://i.ibb.co/SwKYKWKn/a34acfaf79c2.jpg")

# # ------------------ Commands ------------------
commands = [
    "start","help","myplan","refer","id","set_free_limit","reset_free_count","update",
    "verification","admin","free","toggle_refer","check_refers","addadmin","deladmin","listadmin","stats",
    "ban","unban","dbroadcast","broadcast","listfsub","delfsub","addfsub","del_shortner","list_shortner",
    "add_shortner","status","addpaid","removepaid","listpaid","restart","set","cleanup","adddump","deldump",
    "listdump","layout","hmanga","waiting_timer"
]
ADMIN_CMD = [
    "set_free_limit","reset_free_count","update","genlink","batch","scrapper","waiting_timer"
    "verification","admin","free","toggle_refer","check_refers","addadmin","deladmin","listadmin","stats",
    "ban","unban","dbroadcast","broadcast","listfsub","delfsub","addfsub","del_shortner","list_shortner",
    "add_shortner","status","addpaid","removepaid","listpaid","restart","set","cleanup","adddump","deldump",
    "listdump","layout","hmanga"
]

MERCHANT_ID = "SVVpup68620648774865"
UPI_ID = "paytmqr2810050501011mrnaqoeh7ve@paytm"
PLANS = [
    {"days": 7, "price": "₹15"},
    {"days": 30, "price": "₹65"},
    {"days": 90, "price": "₹195"},
    {"days": 180, "price": "₹380"},
    {"days": 365, "price": "₹780"}
]


# ------------------ Logging ------------------
logging.getLogger("pyrogram").setLevel(logging.WARNING)
LOGGER = lambda name: logging.getLogger(name)

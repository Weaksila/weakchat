# ==========================================
#   TELEGRAM AUTO MUSIQA BOT - SOZLAMALAR
# ==========================================

import os

# 1. BOT TOKEN - @BotFather dan olingan token
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# 1.1 GEMINI API KALITI (AI DJ uchun)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# 2. KANAL ID - Misol: "@mening_kanalim" yoki "-1001234567890"
CHANNEL_ID = os.getenv("CHANNEL_ID", "@carmusicweak")

# 3. INTERVAL - Har necha daqiqada musiqa yuborish (default: 1 daqiqa)
INTERVAL_MINUTES = 1

# 4. QIDIRUV SO'ZLARI - Bot shu mavzularda musiqa qidiradi
# 4. QIDIRUV SO'ZLARI - Bot shu mavzularda musiqa qidiradi
MORNING_QUERIES = [
    "uzbek rap 2024 official",
    "uzbek trap 2024 official",
    "uzbek hip hop 2024",
    "uzbek music 2024 official",
    "navai 2024 official",
    "jony 2024 official",
    "uzbek song 2024",
    "uzbek bass boosted 2024",
    "phonk music 2024 official",
    "russian phonk drift 2024 best quality",
    "bass boosted english 2024 official",
    "car music bass boosted 320kbps",
    "slap house 2024 official music video",
    "russian trap 2024 official",
    "electronic bass music 2024"
]

DAY_QUERIES = [
    "uzbek pop 2024 official",
    "uzbek hit 2024 official",
    "uzbek dance 2024 official",
    "uzbek song 2024 hit",
    "navai new song 2024",
    "jony new song 2024",
    "uzbek music 2024 hit",
    "russian hit 2024 official video",
    "english pop hit 2024 official audio",
    "car music mix 2024 best quality",
    "tiktok mashup 2024 official",
    "russian club music 2024 official",
    "electronic dance music hits 2024 official",
    "bass boosted car music 2024 320kbps",
    "russian pop 2024 official",
    "english dance hits 2024"
]

NIGHT_QUERIES = [
    "uzbek lofi chill 2024 official",
    "uzbek chill music 2024",
    "uzbek slow 2024 official",
    "uzbek romantic 2024 official",
    "uzbek sad song 2024",
    "uzbek love song 2024",
    "russian lofi night high quality",
    "english deep house vocal official",
    "chill car music night drive 2024",
    "synthwave night drive 2024 official",
    "russian chill beats 2024",
    "english chill hop 2024",
    "ambient music night drive",
    "deep house chill 2024"
]

# 5. YUKLAB OLISH PAPKASI
DOWNLOAD_FOLDER = "downloads"

# 6. BIR VAQTDA NECHTA MUSIQA YUKLAB OLISH
MAX_DOWNLOADS = 20

# 7. MUSIQA UZUNLIGI CHEGARASI (soniya) - 0 = cheksiz
MAX_DURATION = 360   # 6 daqiqa (eng ko'pi)
MIN_DURATION = 120   # 2 daqiqa (eng kami)

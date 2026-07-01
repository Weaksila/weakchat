# ==========================================
#   TELEGRAM AUTO MUSIQA BOT - SOZLAMALAR
# ==========================================

import os

# 1. BOT TOKEN - @BotFather dan olingan token
BOT_TOKEN = os.getenv("BOT_TOKEN", "8706774509:AAEjSoPem3btR8_zpuiA8GW9pUd7a8BKkf4")

# 1.1 GEMINI API KALITI (AI DJ uchun)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# 2. KANAL ID - Misol: "@mening_kanalim" yoki "-1001234567890"
CHANNEL_ID = os.getenv("CHANNEL_ID", "@carmusicweak")

# 3. INTERVAL - Har necha daqiqada musiqa yuborish (default: 1 daqiqa)
INTERVAL_MINUTES = 1

# 4. QIDIRUV SO'ZLARI - Tillar bo'yicha
UZBEK_QUERIES = [
    "uzbek hit 2025 million views",
    "uzbek viral song 2025",
    "uzbek music 2025 official",
    "uzbek rap 2025 trend",
    "uzbek bass boosted 2025",
    "uzbek new song 2025",
    "tashkent hit music 2025",
    "uzb pop music 2025",
]

RUSSIAN_QUERIES = [
    "russian viral hit 2025 official",
    "russian hit 2025 trend",
    "jony 2025 new song",
    "navai 2025 new song",
    "russian phonk car music 2025",
    "russian deep house 2025",
    "russian pop hits 2025",
    "shazam top russian hits 2025",
]

ENGLISH_QUERIES = [
    "top hits 2025 most played",
    "billie eilish hit 2025 official",
    "sabrina carpenter hit song 2025",
    "trending music 2025 most viewed",
    "viral hit song 2025 official",
    "the weeknd 2025 new hit",
    "dua lipa 2025 hit official",
    "drake 2025 new hit",
    "post malone 2025 new song",
    "taylor swift 2025 hit official",
    "pop hits 2025 chart topper",
]

# 5. YUKLAB OLISH PAPKASI
DOWNLOAD_FOLDER = "downloads"

# 6. BIR VAQTDA NECHTA MUSIQA YUKLAB OLISH
MAX_DOWNLOADS = 20

# 7. MUSIQA UZUNLIGI CHEGARASI (soniya) - 0 = cheksiz
MAX_DURATION = 360   # 6 daqiqa (eng ko'pi)
MIN_DURATION = 120   # 2 daqiqa (eng kami)

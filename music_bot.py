import asyncio
import logging
import os
import random
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import yt_dlp
from telegram import Bot, ReactionTypeEmoji
from telegram.error import TelegramError
from datetime import datetime
from google import genai
from config import (
    BOT_TOKEN, CHANNEL_ID, INTERVAL_MINUTES,
    MORNING_QUERIES, DAY_QUERIES, NIGHT_QUERIES,
    DOWNLOAD_FOLDER,
    MAX_DOWNLOADS, MAX_DURATION, MIN_DURATION,
    GEMINI_API_KEY
)

# ─── LOGGING ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    format='%(asctime)s | %(levelname)s | %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def get_time_based_query() -> str:
    """Hozirgi vaqtga qarab kerakli mavzuni tanlash"""
    hour = datetime.now().hour
    if 6 <= hour < 12:
        return random.choice(MORNING_QUERIES)
    elif 12 <= hour < 19:
        return random.choice(DAY_QUERIES)
    else:
        return random.choice(NIGHT_QUERIES)

async def get_ai_dj_query() -> str:
    """Gemini API orqali aniq bitta xit musiqani o'ylab topish"""
    if not GEMINI_API_KEY or GEMINI_API_KEY == "SIZNING_GEMINI_API_KALITINGIZ":
        return get_time_based_query()
        
    hour = datetime.now().hour
    lang = random.choice(["uzbek", "russian", "english"])
    if 6 <= hour < 12:
        vibe = f"energetic phonk, slap house, bass boosted car music ({lang})"
    elif 12 <= hour < 19:
        vibe = f"popular hit, club remix, tiktok viral music ({lang})"
    else:
        vibe = f"chill lofi, deep house, slowed and reverb, night drive music ({lang})"

    prompt = (
        f"You are an expert car music DJ. Name exactly ONE real, trending, high-quality track "
        f"in {lang} language that fits this vibe: {vibe}. "
        f"Reply ONLY with 'Artist Name - Song Name'. No quotes, no extra text."
    )
    
    try:
        def fetch_gemini():
            client = genai.Client(api_key=GEMINI_API_KEY)
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt,
            )
            return response.text

        result = await asyncio.to_thread(fetch_gemini)
        query = result.strip(' "\'\n')
        
        if len(query) < 80 and "-" in query:
            logger.info(f"🧠 Gemini AI Tanladi: {query}")
            return query
    except Exception as e:
        logger.warning(f"⚠️ Gemini AI xatolik berdi (Zaxiraga o'tildi): {e}")
        
    return get_time_based_query()

# ─── GLOBAL ────────────────────────────────────────────────────────────────────
SENT_SONGS_FILE = "sent_songs.json"
download_path = Path(DOWNLOAD_FOLDER)
download_path.mkdir(exist_ok=True)


def load_sent_songs() -> set:
    """Yuborilgan qo'shiqlar ro'yxatini yuklash"""
    if Path(SENT_SONGS_FILE).exists():
        with open(SENT_SONGS_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_sent_songs(sent: set):
    """Yuborilgan qo'shiqlar ro'yxatini saqlash"""
    with open(SENT_SONGS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(sent), f, ensure_ascii=False)


def get_downloaded_songs() -> list:
    """Yuklangan musiqa fayllarini olish"""
    extensions = ['.mp3']
    songs = []
    for ext in extensions:
        songs.extend(download_path.glob(f"*{ext}"))
    return songs


def verify_audio_quality(file_path: Path) -> bool:
    """MP3 fayl sifatini tekshirish (bitrate va hajm)"""
    try:
        from mutagen.mp3 import MP3
        audio = MP3(file_path)
        
        # Bitrate tekshirish (kamida 192 kbps)
        bitrate = audio.info.bitrate / 1000  # kbps ga o'tkazish
        if bitrate < 192:
            logger.warning(f"⚠️ Past bitrate: {file_path.name} ({bitrate:.0f} kbps)")
            return False
        
        # Fayl hajmi tekshirish (kamida 2 MB)
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb < 2:
            logger.warning(f"⚠️ Kichik fayl: {file_path.name} ({file_size_mb:.1f} MB)")
            return False
        
        logger.info(f"✅ Sifatli audio: {file_path.name} ({bitrate:.0f} kbps, {file_size_mb:.1f} MB)")
        return True
        
    except Exception as e:
        logger.warning(f"⚠️ Audio sifatini tekshirib bo'lmadi: {file_path.name} - {e}")
        return True # Xatolik bo'lsa, faylni qabul qilamiz


def search_and_download_music(query: str, count: int = 5) -> list:
    """
    YouTube dan musiqa qidirish va yuklab olish.
    Qaytaradi: yuklangan fayl yo'llari ro'yxati
    """
    downloaded = []

    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio/best',
        'outtmpl': str(download_path / '%(title)s.%(ext)s'),
        'writethumbnail': True,
        'postprocessors': [
            {'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '320'},
            {'key': 'FFmpegMetadata'},
            {'key': 'EmbedThumbnail'},
        ],
        'quiet': True,
        'no_warnings': True,
        'noplaylist': True,
        'match_filter': yt_dlp.utils.match_filter_func('!is_live & duration >= 120 & duration <= 600'),
        'ignoreerrors': True,
        'retries': 5,
        'socket_timeout': 60,
        'geo_bypass': True,
        'extractor_args': {
            'youtube': {
                'lang': ['en'],
                'player_client': ['ios', 'android']
            }
        },
        'download_archive': str(download_path / 'downloaded_archive.txt'),
    }

    search_term = f"ytsearch{count}:{query}"
    logger.info(f"🔍 Qidirilmoqda: '{query}' ({count} ta)")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            result = ydl.extract_info(search_term, download=True)

            if result and 'entries' in result:
                for entry in result['entries']:
                    if entry is None:
                        continue
                    
                    # Sifat filtrlari
                    view_count = entry.get('view_count', 0) or 0
                    upload_date = entry.get('upload_date', '') or ''
                    avg_rating = entry.get('average_rating', 0) or 0

                    # Kamida 100,000 ko'rish bo'lishi kerak
                    if view_count and view_count < 100000:
                        logger.info(f"  ⏭️ O'tkazildi: {entry.get('title', 'Unknown')} (ko'rish: {view_count})")
                        continue

                    # 2023 yildan keygi yuklangan bo'lishi kerak
                    if upload_date and len(upload_date) >= 8:
                        try:
                            year = int(upload_date[:4])
                            if year < 2023:
                                logger.info(f"  ⏭️ O'tkazildi: {entry.get('title', 'Unknown')} (yil: {year})")
                                continue
                        except (ValueError, TypeError):
                            pass

                    # Reyting 4.0 dan yuqori bo'lishi kerak
                    if avg_rating and avg_rating > 0 and avg_rating < 4.0:
                        logger.info(f"  ⏭️ O'tkazildi: {entry.get('title', 'Unknown')} (reyting: {avg_rating})")
                        continue
                    
                    title = entry.get('title', 'Unknown')
                    # .mp3 formatda saqlanadi
                    mp3_file = download_path / f"{title}.mp3"
                    if mp3_file.exists():
                        # Audio sifatini tekshirish
                        if verify_audio_quality(mp3_file):
                            downloaded.append(mp3_file)
                            logger.info(f"  ✅ Yuklandi: {title} (👁️ {view_count:,} | ⭐ {avg_rating})")
                        else:
                            # Past sifatli faylni o'chirish
                            mp3_file.unlink(missing_ok=True)
                            logger.info(f"  🗑️ O'chirildi (past sifat): {title}")

    except Exception as e:
        logger.error(f"❌ Yuklab olishda xato: {e}")

    return downloaded


async def ensure_music_available() -> bool:
    """
    Agar musiqa ozayib ketsa, internetdan yangilarini yuklab oladi.
    """
    songs = get_downloaded_songs()
    sent = load_sent_songs()
    unsent = [s for s in songs if s.name not in sent]

    if len(unsent) < 3:
        logger.info("📥 Musiqa kam qoldi. Internetdan yangi musiqalar yuklanmoqda...")

        query = await get_ai_dj_query()
        new_songs = await asyncio.to_thread(search_and_download_music, query, count=MAX_DOWNLOADS)

        if new_songs:
            logger.info(f"🎵 {len(new_songs)} ta yangi musiqa yuklandi!")
            return True
        else:
            logger.warning("⚠️ Yangi musiqa yuklab olinmadi. Tarmoqni tekshiring.")
            return False

    return True


def get_next_song() -> Path | None:
    """Keyingi yuborilishi kerak bo'lgan musiqani tanlash"""
    songs = get_downloaded_songs()
    sent = load_sent_songs()
    unsent = [s for s in songs if s.name not in sent]

    # Agar hamma musiqa yuborilgan bo'lsa, ro'yxatni tozala
    if not unsent:
        logger.info("🔄 Barcha qo'shiqlar yuborildi. Ro'yxat yangilanmoqda...")
        sent = set()
        save_sent_songs(sent)
        unsent = songs

    if not unsent:
        return None

    return random.choice(unsent)


async def apply_slowed_reverb(input_path: Path) -> Path:
    """Musiqani Slowed & Reverb versiyasiga aylantirish (5% ehtimollik bilan)"""
    if random.random() > 0.05:
        return input_path # 95% hollarda oddiy o'zgarishsiz qoladi

    logger.info(f"🎛️ Slowed & Reverb effekti qo'shilmoqda: {input_path.name}")
    output_path = input_path.with_name(f"[Slowed + Reverb] {input_path.name}")
    
    cmd = [
        "ffmpeg", "-y", "-i", str(input_path),
        "-filter_complex", "atempo=0.85,aecho=0.8:0.8:250:0.5",
        "-b:a", "320k", str(output_path)
    ]
    
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        await process.communicate()
        
        if output_path.exists():
            input_path.unlink(missing_ok=True) # Eskisini o'chiramiz
            return output_path
    except Exception as e:
        logger.error(f"❌ Effekt qo'shishda xato: {e}")
        
    return input_path


async def send_music(bot: Bot):
    """Kanalga musiqa yuborish"""
    # Avval musiqa borligini tekshirish
    await ensure_music_available()

    song = get_next_song()
    if song is None:
        logger.error("❌ Yuborish uchun musiqa topilmadi!")
        return

    try:
        title = song.stem.replace('_', ' ').replace('-', ' ')
        # Keraksiz so'zlarni (Official, Music Video, Audio) olib tashlash
        title = re.sub(r'(?i)(\(|\[)?(official|video|audio|music|premiere|premyera|lyric|hd|4k).*?(\)|\])?', '', title).strip()
        # Nom juda uzun bo'lsa, qisqartirish
        if len(title) > 60:
            title = title[:57] + "..."

        # 30% ehtimollik bilan Slowed & Reverb qilish
        song = await apply_slowed_reverb(song)
        if "[Slowed + Reverb]" in song.name:
            title = f"{title} (Slowed & Reverb)"

        logger.info(f"📤 Yuborilmoqda: {song.name[:50]}...")

        # Rasm (Thumbnail) borligini tekshirish
        thumb_path = Path("logo.png")
        thumb = open(thumb_path, 'rb') if thumb_path.exists() else None

        msg = await bot.send_audio(
            chat_id=CHANNEL_ID,
            audio=song,
            title=title,
            caption=f"🎧 {CHANNEL_ID}",
            thumbnail=thumb,
            parse_mode="Markdown",
            read_timeout=120,
            write_timeout=120,
            connect_timeout=30,
        )
        
        if thumb:
            thumb.close()
            
        # Avtomatik reaksiya qo'shish (🔥, ❤️, ⚡️, 🎧, 🎉)
        try:
            reaction_emoji = random.choice(["🔥", "❤️", "⚡️", "🎧", "🎉"])
            await bot.set_message_reaction(
                chat_id=CHANNEL_ID, 
                message_id=msg.message_id, 
                reaction=[ReactionTypeEmoji(reaction_emoji)]
            )
            logger.info(f"✅ Reaksiya qo'yildi: {reaction_emoji}")
        except Exception as e:
            pass # Reaksiya qo'yishda kichik xatolik bo'lsa indamaymiz

        # Yuborilganlar ro'yxatiga qo'shish
        sent = load_sent_songs()
        sent.add(song.name)
        save_sent_songs(sent)

        logger.info(f"✅ Yuborildi: {song.name[:50]}")
        
        # Xotira to'lmasligi uchun faylni o'chirish
        try:
            song.unlink(missing_ok=True)
            logger.info(f"🗑️ Fayl xotiradan o'chirildi: {song.name}")
        except Exception as e:
            logger.warning(f"⚠️ Faylni o'chirishda xatolik: {e}")

    except TelegramError as e:
        logger.error(f"❌ Telegram xatosi: {e}")
        if "file is too big" in str(e).lower():
            logger.warning(f"⚠️ Fayl juda katta. O'chirilmoqda: {song.name}")
            song.unlink(missing_ok=True)
    except FileNotFoundError:
        logger.error(f"❌ Fayl topilmadi: {song}")
    except Exception as e:
        logger.error(f"❌ Kutilmagan xato: {e}")


async def initial_download():
    """Botni ishga tushirishda birinchi musiqa to'plamini yuklab olish"""
    songs = get_downloaded_songs()
    if len(songs) < 5:
        logger.info("🚀 Birinchi musiqa to'plami yuklanmoqda, iltimos kuting...")
        query = await get_ai_dj_query()
        new_songs = await asyncio.to_thread(search_and_download_music, query, count=MAX_DOWNLOADS)
        logger.info(f"✅ {len(new_songs)} ta musiqa yuklandi va tayyor!")
    else:
        logger.info(f"✅ {len(songs)} ta musiqa allaqachon yuklangan.")


async def auto_refill_loop():
    """Har 30 daqiqada yangi musiqalar yuklab turish (fon jarayoni)"""
    while True:
        try:
            await asyncio.sleep(30 * 60)  # 30 daqiqa
            songs = get_downloaded_songs()
            sent = load_sent_songs()
            unsent = [s for s in songs if s.name not in sent]

            if len(unsent) < MAX_DOWNLOADS // 2:
                logger.info("🔄 Fonda yangi musiqalar yuklanmoqda...")
                query = await get_ai_dj_query()
                await asyncio.to_thread(search_and_download_music, query, count=MAX_DOWNLOADS)
        except Exception as e:
            logger.error(f"❌ Fon jarayonida xato: {e}")
            await asyncio.sleep(60) # Xato bo'lsa 1 daqiqa kutib qayta urinish


async def scheduler(bot: Bot):
    """Asosiy scheduler - har INTERVAL_MINUTES daqiqada musiqa yuboradi"""
    interval_seconds = INTERVAL_MINUTES * 60

    logger.info("=" * 50)
    logger.info("🤖 TELEGRAM MUSIQA BOT ISHGA TUSHDI")
    logger.info(f"📡 Kanal: {CHANNEL_ID}")
    logger.info(f"⏰ Interval: har {INTERVAL_MINUTES} daqiqada")
    logger.info("=" * 50)

    # Boshlang'ich yuklab olish
    await initial_download()

    # Fon jarayoni ishga tushirish
    asyncio.create_task(auto_refill_loop())

    # Birinchi musiqani darhol yuborish
    await send_music(bot)

    # Keyin har intervalda yuborish
    while True:
        try:
            logger.info(f"⏳ Keyingi musiqa {INTERVAL_MINUTES} daqiqadan so'ng...")
            await asyncio.sleep(interval_seconds)
            await send_music(bot)
        except Exception as e:
            logger.error(f"❌ Asosiy loopda xato yuz berdi: {e}")
            await asyncio.sleep(10)


def start_health_server():
    """Render Web Service uchun health check server"""
    port = int(os.getenv("PORT", "10000"))

    class HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"OK")

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info(f"🌐 Health server ishga tushdi: port {port}")


async def main():
    """Asosiy funksiya"""
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN topilmadi! Environment variable yoki config.py ni tekshiring.")
        return

    # FFmpeg borligini tekshirish
    import shutil
    if not shutil.which("ffmpeg"):
        logger.warning("⚠️ FFmpeg topilmadi! ffmpeg_installer o'rnatilmoqda...")

    start_health_server()

    bot = Bot(token=BOT_TOKEN)

    # Bot ulangan-ulganmasligini tekshirish
    try:
        me = await bot.get_me()
        logger.info(f"✅ Bot ulandi: @{me.username} — {me.full_name}")
    except TelegramError as e:
        logger.error(f"❌ BOT TOKEN xato: {e}")
        logger.error("config.py da BOT_TOKEN ni to'g'ri kiriting!")
        return

    # Kanal borligini tekshirish
    try:
        chat = await bot.get_chat(CHANNEL_ID)
        logger.info(f"✅ Kanal topildi: {chat.title}")
    except TelegramError as e:
        logger.error(f"❌ Kanal topilmadi: {e}")
        logger.error("CHANNEL_ID ni to'g'ri kiriting va botni admin qilib qo'shing!")
        return

    await scheduler(bot)


if __name__ == "__main__":
    asyncio.run(main())

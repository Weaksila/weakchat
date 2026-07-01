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
    UZBEK_QUERIES, RUSSIAN_QUERIES, ENGLISH_QUERIES,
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

def get_time_based_query(lang: str) -> str:
    """Berilgan til bo'yicha mos keladigan mavzuni tanlash"""
    if lang == "uzbek":
        return random.choice(UZBEK_QUERIES)
    elif lang == "russian":
        return random.choice(RUSSIAN_QUERIES)
    else:
        return random.choice(ENGLISH_QUERIES)

async def get_ai_dj_query(lang: str) -> str:
    """Gemini API orqali berilgan tilda aniq bitta xit musiqani o'ylab topish"""
    if not GEMINI_API_KEY or GEMINI_API_KEY == "SIZNING_GEMINI_API_KALITINGIZ":
        return get_time_based_query(lang)
        
    vibe = "viral hit, trending energetic song, TikTok viral, top chart, mega popular track"

    prompt = (
        f"You are a world-class music curator. Name exactly ONE real, highly popular song "
        f"in {lang} language that is currently TRENDING or was a MEGA HIT (100M+ views). "
        f"Vibe: {vibe}. "
        f"Reply ONLY with 'Artist Name - Song Name'. No quotes, no extra text. "
        f"Do NOT output anything else."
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
            logger.info(f"🧠 Gemini AI Tanladi ({lang}): {query}")
            return query
    except Exception as e:
        logger.warning(f"⚠️ Gemini AI xatolik berdi ({lang}) (Zaxiraga o'tildi): {e}")
        
    return get_time_based_query(lang)

# ─── GLOBAL ────────────────────────────────────────────────────────────────────
SENT_SONGS_FILE = "sent_songs.json"
download_path = Path(DOWNLOAD_FOLDER)
download_path.mkdir(exist_ok=True)


def load_sent_songs() -> set:
    """Yuborilgan qo'shiqlar ro'yxatini xavfsiz yuklash"""
    if Path(SENT_SONGS_FILE).exists():
        try:
            with open(SENT_SONGS_FILE, "r", encoding="utf-8") as f:
                content = json.load(f)
                return set(content) if isinstance(content, list) else set()
        except json.JSONDecodeError:
            logger.warning("⚠️ sent_songs.json fayli buzilgan. Yangi ro'yxat yaratiladi.")
            backup = Path(SENT_SONGS_FILE).with_suffix(".bak")
            try:
                Path(SENT_SONGS_FILE).replace(backup)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"⚠️ sent_songs.json o'qishda xato: {e}")
    return set()


def save_sent_songs(sent: set):
    """Yuborilgan qo'shiqlar ro'yxatini atomik (xavfsiz) saqlash"""
    temp_file = Path(SENT_SONGS_FILE).with_suffix(".tmp")
    try:
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(list(sent), f, ensure_ascii=False)
        temp_file.replace(SENT_SONGS_FILE)
    except Exception as e:
        logger.error(f"⚠️ sent_songs.json yozishda xato: {e}")
        try:
            temp_file.unlink(missing_ok=True)
        except Exception:
            pass


# ─── ROTATION STATE ────────────────────────────────────────────────────────────
LANGUAGES = ["uzbek", "russian", "english"]
ROTATION_STATE_FILE = "rotation_state.json"

def load_rotation_state() -> str:
    """Navbatdagi tilni yuklash"""
    if Path(ROTATION_STATE_FILE).exists():
        try:
            with open(ROTATION_STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
                if state.get("next_lang") in LANGUAGES:
                    return state["next_lang"]
        except Exception:
            pass
    return "uzbek"


def save_rotation_state(lang: str):
    """Navbatdagi tilni saqlash"""
    try:
        with open(ROTATION_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"next_lang": lang}, f)
    except Exception as e:
        logger.error(f"⚠️ Rotation state saqlashda xato: {e}")


def get_next_language(current_lang: str) -> str:
    """Ketma-ketlik bo'yicha keyingi tilni aniqlash"""
    idx = LANGUAGES.index(current_lang)
    next_idx = (idx + 1) % len(LANGUAGES)
    return LANGUAGES[next_idx]


def get_downloaded_songs(lang: str) -> list:
    """Ma'lum bir tildagi yuklangan musiqa fayllarini olish"""
    lang_path = download_path / lang
    lang_path.mkdir(exist_ok=True)
    extensions = ['.mp3']
    songs = []
    try:
        for ext in extensions:
            songs.extend(lang_path.glob(f"*{ext}"))
    except Exception as e:
        logger.error(f"⚠️ {lang} musiqalarini o'qishda xato: {e}")
    return songs


def cleanup_downloads_folder():
    """Yuklanganlar papkasidagi barcha vaqtinchalik yoki 1 soatdan eski fayllarni tozalash (disk to'lmasligi uchun)"""
    try:
        sent = load_sent_songs()
        for lang in LANGUAGES:
            lang_path = download_path / lang
            if not lang_path.exists():
                continue
            for item in lang_path.iterdir():
                if item.is_file():
                    if item.name == "downloaded_archive.txt":
                        continue
                    file_age = datetime.now().timestamp() - item.stat().st_mtime
                    if item.name in sent or file_age > 3600 or item.suffix not in ['.mp3', '.png']:
                        item.unlink(missing_ok=True)
                        logger.info(f"🗑️ Keraksiz/Eski fayl o'chirildi: {lang}/{item.name}")
    except Exception as e:
        logger.warning(f"⚠️ Diskni tozalashda xatolik: {e}")


def verify_audio_quality(file_path: Path) -> bool:
    """MP3 fayl sifatini tekshirish (bitrate, sample rate va hajm)"""
    try:
        from mutagen.mp3 import MP3
        audio = MP3(file_path)
        
        # Bitrate tekshirish (kamida 192 kbps, idealda 320 kbps)
        bitrate = audio.info.bitrate / 1000  # kbps ga o'tkazish
        if bitrate < 192:
            logger.warning(f"⚠️ Past bitrate: {file_path.name} ({bitrate:.0f} kbps)")
            return False
            
        # Sample rate (tovush chastotasi) tekshirish (kamida 44100 Hz bo'lishi kerak)
        sample_rate = audio.info.sample_rate
        if sample_rate < 44100:
            logger.warning(f"⚠️ Past chastota (sample rate): {file_path.name} ({sample_rate} Hz)")
            return False
        
        # Fayl hajmi tekshirish (kamida 3 MB bo'lishi kerak - sifatli 3 daqiqalik MP3 uchun minimum)
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb < 3.0:
            logger.warning(f"⚠️ Kichik fayl o'lchami: {file_path.name} ({file_size_mb:.1f} MB)")
            return False
        
        logger.info(f"✅ Sifat standartlariga mos keldi: {file_path.name} ({bitrate:.0f} kbps, {sample_rate} Hz, {file_size_mb:.1f} MB)")
        return True
        
    except Exception as e:
        logger.warning(f"⚠️ Sifatsiz yoki buzilgan audio aniqlandi: {file_path.name} - {e}")
        return False  # Sifatsiz deb hisoblab yubormaymiz


def search_and_download_music(query: str, count: int = 5, lang: str = "uzbek") -> list:
    """
    YouTube dan musiqa qidirish va ma'lum til papkasiga yuklab olish.
    Qaytaradi: yuklangan fayl yo'llari ro'yxati
    """
    downloaded = []
    lang_path = download_path / lang
    lang_path.mkdir(exist_ok=True)

    ydl_opts = {
        'format': 'bestaudio[abr>=160]/bestaudio[ext=m4a]/bestaudio/best',
        'outtmpl': str(lang_path / '%(title)s.%(ext)s'),
        'writethumbnail': True,
        'postprocessors': [
            {'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '320'},
            {'key': 'FFmpegMetadata'},
            {'key': 'EmbedThumbnail'},
        ],
        'quiet': True,
        'no_warnings': True,
        'noplaylist': True,
        'match_filter': yt_dlp.utils.match_filter_func('!is_live & duration >= 100 & duration <= 660'),
        'playlistend': 3,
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
        'download_archive': str(lang_path / 'downloaded_archive.txt'),
    }

    search_term = f"ytsearch{count}:{query}"
    logger.info(f"🔍 Qidirilmoqda ({lang.upper()}): '{query}' ({count} ta)")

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

                    # Kamida 1,000,000 (1M) ko'rish bo'lishi kerak — faqat HIT musiqalar
                    if view_count and view_count < 1_000_000:
                        logger.info(f"  ⏭️ O'tkazildi (kam ko'rilgan): {entry.get('title', 'Unknown')} ({view_count:,} ko'rish)")
                        continue

                    logger.info(f"  🔥 HIT topildi: {entry.get('title', 'Unknown')} ({view_count:,} ko'rish)")
                    
                    title = entry.get('title', 'Unknown')
                    # .mp3 formatda saqlanadi
                    mp3_file = lang_path / f"{title}.mp3"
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


async def ensure_music_available(lang: str) -> bool:
    """
    Agar ma'lum tildagi musiqa ozayib ketsa, internetdan yangilarini yuklab oladi.
    """
    songs = get_downloaded_songs(lang)
    sent = load_sent_songs()
    unsent = [s for s in songs if s.name not in sent]

    if len(unsent) < 2:
        logger.info(f"📥 {lang.upper()} musiqasi kam qoldi. Yangilari yuklanmoqda...")

        query = await get_ai_dj_query(lang)
        new_songs = await asyncio.to_thread(search_and_download_music, query, count=3, lang=lang)

        if new_songs:
            logger.info(f"🎵 {len(new_songs)} ta yangi {lang.upper()} musiqa yuklandi!")
            return True
        else:
            logger.warning(f"⚠️ {lang.upper()} musiqa yuklab olinmadi. Tarmoqni tekshiring.")
            return False

    return True


def get_next_song(lang: str) -> Path | None:
    """Tegishli tildagi yuborilishi kerak bo'lgan musiqani tanlash"""
    songs = get_downloaded_songs(lang)
    sent = load_sent_songs()
    unsent = [s for s in songs if s.name not in sent]

    # Agar hamma musiqa yuborilgan bo'lsa, ro'yxatni tozala (faqat shu til uchun)
    if not unsent and songs:
        logger.info(f"🔄 Barcha {lang.upper()} qo'shiqlari yuborildi. Ro'yxat yangilanmoqda...")
        song_names = {s.name for s in songs}
        sent = sent - song_names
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
    """Kanalga navbatdagi tildagi musiqani yuborish (Uzbek -> Russian -> English)"""
    current_lang = load_rotation_state()
    logger.info(f"🎵 Navbatdagi musiqa tili: {current_lang.upper()}")

    # Avval musiqa borligini tekshirish
    await ensure_music_available(current_lang)

    song = get_next_song(current_lang)
    if song is None:
        logger.error(f"❌ {current_lang.upper()} uchun yuborishga musiqa topilmadi! Navbat o'tkaziladi.")
        next_lang = get_next_language(current_lang)
        save_rotation_state(next_lang)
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

        logger.info(f"📤 Yuborilmoqda [{current_lang.upper()}]: {song.name[:50]}...")

        # Rasm (Thumbnail) borligini tekshirish
        thumb_path = Path("logo.png")
        thumb = open(thumb_path, 'rb') if thumb_path.exists() else None

        # Yuborishga urinishlar
        max_retries = 3
        msg = None
        for attempt in range(1, max_retries + 1):
            try:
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
                break  # Muvaffaqiyatli bo'lsa sikldan chiqish
            except TelegramError as e:
                err_msg = str(e).lower()
                if "retry after" in err_msg:
                    # Telegram rate limitga tushganda kutish va qayta urinish
                    reg = re.search(r'retry after (\d+)', err_msg)
                    seconds = int(reg.group(1)) if reg else 30
                    logger.warning(f"⚠️ Telegram Rate Limit! {seconds} soniya kutilmoqda (Urinish {attempt}/{max_retries})...")
                    await asyncio.sleep(seconds)
                elif "file is too big" in err_msg:
                    logger.error(f"❌ Fayl o'lchami juda katta, keyingi urinish bekor qilindi.")
                    raise e
                else:
                    if attempt == max_retries:
                        raise e
                    logger.warning(f"⚠️ Telegram xatosi yuz berdi ({e}). {attempt * 5} soniyadan so'ng qayta uriniladi...")
                    await asyncio.sleep(attempt * 5)
        
        if thumb:
            thumb.close()
            
        if msg is not None:
            # Avtomatik reaksiya qo'shish (🔥, ❤️, ⚡️, 🎧, 🎉)
            try:
                reaction_emoji = random.choice(["🔥", "❤️", "⚡️", "🎧", "🎉"])
                await bot.set_message_reaction(
                    chat_id=CHANNEL_ID, 
                    message_id=msg.message_id, 
                    reaction=[ReactionTypeEmoji(reaction_emoji)]
                )
                logger.info(f"✅ Reaksiya qo'yildi: {reaction_emoji}")
            except Exception:
                pass # Reaksiya xatosi botni to'xtatmasligi kerak

            # Yuborilganlar ro'yxatiga qo'shish
            sent = load_sent_songs()
            sent.add(song.name)
            save_sent_songs(sent)

            logger.info(f"✅ Yuborildi: {song.name[:50]}")
            
            # Navbatdagi tilga o'tkazish
            next_lang = get_next_language(current_lang)
            save_rotation_state(next_lang)
            logger.info(f"➡️ Navbat {next_lang.upper()} tiliga o'tkazildi.")
        
        # Faylni o'chirish (Muvaffaqiyatli yoki muvaffaqiyatsiz bo'lsa ham)
        try:
            song.unlink(missing_ok=True)
            logger.info(f"🗑️ Fayl xotiradan o'chirildi: {song.name}")
        except Exception as e:
            logger.warning(f"⚠️ Faylni o'chirishda xatolik: {e}")

    except TelegramError as e:
        logger.error(f"❌ Telegram yuborish xatosi: {e}")
        if "file is too big" in str(e).lower():
            logger.warning(f"⚠️ Fayl juda katta. O'chirilmoqda: {song.name}")
            song.unlink(missing_ok=True)
    except FileNotFoundError:
        logger.error(f"❌ Fayl topilmadi: {song}")
    except Exception as e:
        logger.error(f"❌ Kutilmagan xato: {e}")
        try:
            song.unlink(missing_ok=True)
        except Exception:
            pass


async def initial_download():
    """Botni ishga tushirishda har bir tildan kamida 1 tadan musiqa yuklab qo'yish"""
    for lang in LANGUAGES:
        songs = get_downloaded_songs(lang)
        sent = load_sent_songs()
        unsent = [s for s in songs if s.name not in sent]
        
        if len(unsent) < 1:
            logger.info(f"🚀 {lang.upper()} uchun boshlang'ich musiqa yuklanmoqda, iltimos kuting...")
            query = await get_ai_dj_query(lang)
            await asyncio.to_thread(search_and_download_music, query, count=3, lang=lang)
            
    logger.info("✅ Barcha tillardagi dastlabki musiqalar tayyor!")


async def auto_refill_loop():
    """Har 30 daqiqada yangi musiqalar yuklab turish va keraksiz fayllarni o'chirish"""
    while True:
        try:
            await asyncio.sleep(30 * 60)  # 30 daqiqa
            cleanup_downloads_folder()  # Garbage Collector ni ishlatish
            
            for lang in LANGUAGES:
                songs = get_downloaded_songs(lang)
                sent = load_sent_songs()
                unsent = [s for s in songs if s.name not in sent]

                if len(unsent) < 2:
                    logger.info(f"🔄 Fonda {lang.upper()} uchun yangi musiqalar yuklanmoqda...")
                    query = await get_ai_dj_query(lang)
                    await asyncio.to_thread(search_and_download_music, query, count=3, lang=lang)
        except Exception as e:
            logger.error(f"❌ Fon jarayonida xato: {e}")
            await asyncio.sleep(60) # Xato bo'lsa 1 daqiqa kutib qayta urinish


async def scheduler(bot: Bot):
    """Asosiy scheduler - har INTERVAL_MINUTES daqiqada ANIQ musiqa yuboradi"""
    interval_seconds = INTERVAL_MINUTES * 60

    logger.info("=" * 50)
    logger.info("🤖 TELEGRAM MUSIQA BOT ISHGA TUSHDI")
    logger.info(f"📡 Kanal: {CHANNEL_ID}")
    logger.info(f"⏰ Interval: har {INTERVAL_MINUTES} daqiqada (ANIQ TIMER)")
    logger.info("=" * 50)

    # Boshlang'ich yuklab olish
    await initial_download()

    # Fon jarayoni ishga tushirish
    asyncio.create_task(auto_refill_loop())

    # Aniq timer: loop.time() asosida keyingi yuborish vaqtini belgilash
    loop = asyncio.get_event_loop()
    next_send_time = loop.time()  # Darhol birinchi yuborishdan boshlash

    while True:
        try:
            # Qolgan kutish vaqtini hisoblash
            now = loop.time()
            wait = max(0, next_send_time - now)

            if wait > 0:
                logger.info(f"⏱️ Keyingi musiqa {wait:.1f} soniyadan so'ng yuboriladi...")
                await asyncio.sleep(wait)

            # Keyingi yuborish vaqtini OLDINDAN belgilash (upload vaqtiga bog'liq emas)
            next_send_time += interval_seconds

            # Musiqani BACKGROUND TASK sifatida yuborish (timerni bloklamaydi)
            asyncio.create_task(send_music(bot))
            logger.info(f"🚀 Musiqa yuborish vazifasi ishga tushirildi!")

        except Exception as e:
            logger.error(f"❌ Asosiy loopda xato: {e}")
            next_send_time += interval_seconds  # Xato bo'lsa ham timerni davom ettir
            await asyncio.sleep(5)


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

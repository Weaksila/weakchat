@echo off
chcp 65001 >nul
echo ==========================================
echo   TELEGRAM AUTO MUSIQA BOT
echo ==========================================
echo.

echo [1/3] Kutubxonalar o'rnatilmoqda...
pip install -r requirements.txt -q
echo     Kutubxonalar tayyor!
echo.

echo [2/3] FFmpeg tekshirilmoqda...
where ffmpeg >nul 2>&1
if %errorlevel% neq 0 (
    echo     FFmpeg topilmadi. ffmpeg-python o'rnatilmoqda...
    pip install imageio[ffmpeg] -q
    python -c "import imageio; imageio.plugins.ffmpeg.download()" 2>nul
)
echo     FFmpeg tayyor!
echo.

echo [3/3] Bot ishga tushirilmoqda...
echo.
echo ==========================================
echo  ESLATMA: config.py faylini to'ldiring!
echo  - BOT_TOKEN  = @BotFather dan oling
echo  - CHANNEL_ID = @kanal_username
echo ==========================================
echo.
python music_bot.py
pause

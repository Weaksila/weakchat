# Telegram Music Bot - Deployment Guide

## Server Deployment Options

### 1. Railway (Recommended)

**Steps:**
1. Push your code to GitHub
2. Go to [railway.app](https://railway.app)
3. Click "New Project" → "Deploy from GitHub repo"
4. Select your repository
5. Railway will automatically detect `nixpacks.toml` and deploy
6. Add environment variables:
   - `BOT_TOKEN`: Your Telegram bot token from @BotFather
   - `CHANNEL_ID`: Your channel ID (e.g., @channelname)
   - `GEMINI_API_KEY`: Google Gemini API key (optional)

### 2. Render

**Steps:**
1. Push your code to GitHub
2. Go to [render.com](https://render.com)
3. Click "New" → "Web Service"
4. Connect your GitHub repository
5. Build command: `pip install -r requirements.txt`
6. Start command: `python music_bot.py`
7. Add environment variables in the "Environment" section

### 3. Docker Deployment

**Local Docker:**
```bash
docker build -t telegram-music-bot .
docker run -d \
  -e BOT_TOKEN="your_bot_token" \
  -e CHANNEL_ID="@your_channel" \
  -e GEMINI_API_KEY="your_gemini_key" \
  telegram-music-bot
```

**Docker Compose:**
```yaml
version: '3.8'
services:
  bot:
    build: .
    environment:
      - BOT_TOKEN=your_bot_token
      - CHANNEL_ID=@your_channel
      - GEMINI_API_KEY=your_gemini_key
    restart: unless-stopped
```

### 4. VPS (Ubuntu/Debian)

**Steps:**
```bash
# Clone repository
git clone your-repo-url
cd your-repo

# Install dependencies
sudo apt update
sudo apt install -y python3 python3-pip ffmpeg

# Install Python packages
pip3 install -r requirements.txt

# Run bot
python3 music_bot.py
```

**With PM2 (for auto-restart):**
```bash
# Install PM2
npm install -g pm2

# Start bot with PM2
pm2 start music_bot.py --name telegram-bot

# Enable auto-start on boot
pm2 startup
pm2 save
```

### 5. Heroku

**Create `Procfile`:**
```
worker: python music_bot.py
```

**Deploy:**
```bash
heroku create your-bot-name
heroku config:set BOT_TOKEN=your_token
heroku config:set CHANNEL_ID=@your_channel
heroku config:set GEMINI_API_KEY=your_gemini_key
git push heroku main
heroku ps:scale worker=1
```

## Important Notes

- **FFmpeg is required** for audio processing (included in Docker/nixpacks)
- **Environment variables** must be set before deployment
- **Persistent storage**: Some platforms may not persist downloaded files between restarts
- **Monitoring**: Check logs regularly to ensure bot is working correctly

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `BOT_TOKEN` | Yes | Telegram bot token from @BotFather |
| `CHANNEL_ID` | Yes | Target channel username or ID |
| `GEMINI_API_KEY` | No | Google Gemini API key for AI music selection |

## Troubleshooting

- **Bot not posting**: Check logs, verify bot is admin in channel
- **Download errors**: Ensure FFmpeg is installed, check internet connection
- **Memory issues**: Reduce `MAX_DOWNLOADS` in config.py

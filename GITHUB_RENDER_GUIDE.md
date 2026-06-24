# GitHub va Render Deployment Qo'llanmasi

## 1. GitHub ga yuklash

### Yangi repository yaratish:
1. [github.com](https://github.com) ga kirib, "New repository" tugmasini bosing
2. Repository nomini kiriting (masalan: `telegram-music-bot`)
3. "Public" yoki "Private" tanlang
4. "Create repository" tugmasini bosing

### Kodni yuklash:
```bash
# GitHub repository manzilini qo'shing (o'zingizning repository URLingizni kiriting)
git remote add origin https://github.com/USERNAME/REPO-NAME.git

# Asosiy branch nomini o'zgartirish (agar kerak bo'lsa)
git branch -M main

# Kodni GitHub'ga yuklash
git push -u origin main
```

**Agar GitHub token so'rasa:**
1. GitHub.com → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. "Generate new token (classic)" tugmasini bosing
3. `repo` huquqini tanlang
4. Tokenni yaratib, nusxalang
5. Terminalda tokenni kiriting

---

## 2. Render ga deployment

### Render.com ga kirish:
1. [render.com](https://render.com) ga kirib ro'yxatdan o'ting
2. GitHub bilan ulang (GitHub account bilan login qiling)

### Yangi Web Service yaratish:
1. Dashboardda "New +" tugmasini bosing
2. "Web Service" ni tanlang

### Sozlamalar:
- **Name:** `telegram-music-bot` (yoki istalgan nom)
- **Region:** Singapore (yoki eng yaqin region)
- **Branch:** `main`
- **Runtime:** Python 3
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python music_bot.py`

### Environment Variables (Muhim!):
Quyidagi o'zgaruvchilarni qo'shing:

| Variable | Value |
|----------|-------|
| `BOT_TOKEN` | Sizning Telegram bot tokeningiz (@BotFather dan olingan) |
| `CHANNEL_ID` | Sizning kanal IDingiz (masalan: @kanalnomi) |
| `GEMINI_API_KEY` | Google Gemini API kalitingiz (ixtiyoriy) |

### Plan:
- **Free** tanlang (bepul plan)

### "Create Web Service" tugmasini bosing

---

## 3. Deploymentdan keyin

- Render avtomatik ravishda kodni yuklaydi va botni ishga tushiradi
- Loglarni ko'rish uchun: Dashboard → Web Service → Logs
- Bot ishlashini tekshirish: Telegram kanaliga kirib, musiqalar kelishini kuzating

---

## 4. Muammolar va yechimlar

**Bot ishlamayapti:**
- Loglarni tekshiring (Logs tab)
- Environment variables to'g'ri ekanligini tekshiring
- Bot kanalda admin ekanligini tekshiring

**FFmpeg xatolik:**
- Renderda FFmpeg avtomatik o'rnadi (Dockerfile orqali)

**Memory limit:**
- Bepul planda 512MB RAM bor
- Agar xatolik bo'lsa, `MAX_DOWNLOADS` ni kamaytirishingiz mumkin

---

## 5. Botni to'xtatish/qayta ishga tushirish

Render Dashboardda:
- "Manual Deploy" → "Deploy latest commit" tugmasi
- Yoki "Restart" tugmasi

---

## 6. Kod yangilanganda

```bash
# O'zgarishlarni qo'shish
git add .
git commit -m "Update description"
git push origin main
```

Render avtomatik ravishda yangi kodni deploy qiladi.

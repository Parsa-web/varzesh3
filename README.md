# ورزش سه | Varzesh3 News Feed

A real-time Persian sports news scraper built with **FastAPI** + **HTML/CSS/JS**.

Scrapes https://www.varzesh3.com and displays the latest 15 news articles with images in a clean, mobile-friendly feed.

## Project Structure

```
repo-root/                   # ← GitHub repo root
├── index.html               # Frontend (GitHub Pages)
├── css/styles.css
├── js/script.js
├── images/
├── .gitignore
├── README.md
├── backend/                 # Render Web Service root
│   ├── main.py
│   ├── requirements.txt
│   └── render.yaml
```

## Quick Start (Local)

### Backend
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload
# → http://127.0.0.1:8000
```

### Frontend
Open `index.html` in a browser (backend must be running on :8000).

## API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/`      | GET    | API info and available endpoints |
| `/news`  | GET    | Latest 15 news articles |
| `/health`| GET    | Health check with cache status |

### Response format (`/news`)
```json
[
  {
    "title": "عنوان خبر",
    "url": "https://www.varzesh3.com/news/...",
    "image": "https://news-cdn.varzesh3.com/pictures/..."
  }
]
```

Articles are cached for **90 seconds**.

---

## Deploy to Production

### 1. Push to GitHub
```bash
git init
git add -A
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/varzesh3-news.git
git push -u origin main
```

### 2. Deploy Backend (Render)
1. Go to https://dashboard.render.com → **New +** → **Web Service**
2. Connect your GitHub repo
3. Configure:

   | Setting | Value |
   |---|---|
   | **Name** | `varzesh3-api` |
   | **Root Directory** | `backend` |
   | **Runtime** | `Python` |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
   | **Instance Type** | Free |

4. Click **Create Web Service**
5. Wait for the build + deploy (~2-3 min)
6. Your URL: `https://varzesh3-api.onrender.com`

### 3. Deploy Frontend (GitHub Pages)
1. On GitHub, go to repo → **Settings** → **Pages**
2. **Source**: `Deploy from a branch`
3. **Branch**: `main`, **folder**: `/ (root)`
4. Click **Save**
5. After ~1 min, your site is at `https://YOUR_USERNAME.github.io/varzesh3-news/`

### 4. Verify
- Backend: `https://varzesh3-api.onrender.com/health` → `{"status":"ok"}`
- Frontend: Open the GitHub Pages URL → 15 news cards with images

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| Backend returns 502 | varzesh3.com HTML changed | Check render logs; scraper selectors may need updating |
| Frontend shows "خطا در دریافت اخبار" | CORS or fetch failure | Open DevTools → Console; verify API URL in `js/script.js` |
| No images in articles | Article lacks OG image | Backend returns `"image": null`; frontend hides the img |
| Cold start delay (15s) | Render free tier | First request after idle is slow; cached afterwards |
| 404 on GitHub Pages | Wrong branch/folder | Must be `main` branch, root `/` folder |

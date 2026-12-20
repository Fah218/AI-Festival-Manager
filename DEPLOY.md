# 🚀 Deployment Guide — Vercel (Frontend) + Render (Backend)

Follow these simple steps to deploy **FESTIVAL.AI** live.

---

## Step 1: Deploy Backend on Render (FastAPI + SQLite)

1. Go to [render.com](https://render.com) and sign in with GitHub.
2. Click **New +** → **Web Service**.
3. Connect your repository: **`Fah218/AI-Festival-Manager`** (branch: `main`).
4. Fill in these exact settings:
   - **Name:** `festival-ai-backend`
   - **Root Directory:** `backend`
   - **Runtime:** `Python 3`
   - **Build Command:**
     ```bash
     pip install -r requirements.txt && python -c "from app.db.init_db import init_db; init_db()"
     ```
   - **Start Command:**
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
5. Click **Create Web Service** and wait for it to go live.
6. Copy your Render URL (example: `https://festival-ai-backend.onrender.com`).

> **Verify Backend:** Open `https://your-render-url.onrender.com/api/health` in your browser—you should see `{"status":"ok"}`.

---

## Step 2: Deploy Frontend on Vercel (React + Vite)

1. Go to [vercel.com](https://vercel.com) and sign in with GitHub.
2. Click **Add New...** → **Project**.
3. Import **`Fah218/AI-Festival-Manager`**.
4. Configure the project:
   - **Framework Preset:** `Vite`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
5. Under **Environment Variables**, add:
   - **Name:** `VITE_API_BASE_URL`
   - **Value:** `https://your-render-url.onrender.com` *(your Render URL from Step 1, no trailing slash)*
6. Click **Deploy** and copy your Vercel URL (example: `https://festival-ai.vercel.app`).

---

## Step 3: Connect CORS on Render

1. Go back to your **Render** service → **Environment**.
2. Add an Environment Variable:
   - **Name:** `CORS_ORIGINS`
   - **Value:** `https://your-vercel-url.vercel.app` *(your Vercel URL from Step 2, no trailing slash)*
3. Click **Save Changes** (Render will automatically redeploy).

---

## ✅ Done!
Open your Vercel URL:
- **Organizer View** loads all 30 events, 10 venues, 50 volunteers, and ₹5L budget from Render.
- **Student Events** lets students sign up, log in, reserve seats, and view live timetable alerts.

# PRIME ESTIAK VPS MAX — Premium Commercial Edition

Full-featured multi-user VPS hosting & selling platform with isolated customer dashboards, dynamic BDT (`৳`) pricing, redeem code system, separate Admin & Customer logins, 20 themes, and Render/Railway 24/7 Keep-Alive.

## Default Credentials & Routes
- **Public Storefront:** `/`
- **BDT Pricing Page:** `/pricing`
- **Redeem Code Activation:** `/redeem`
- **Customer Login (Username + Password):** `/login`
- **Admin Login (Separate & Glitch-Fixed):** `/admin_login`
  - **Default Admin Password:** `estiak69` (can be changed from Admin Settings or `ADMIN_PASSWORD` env var)

## Deploy on Render
1. Push this folder to GitHub.
2. Create a new **Web Service** on Render (it automatically reads `render.yaml`).
3. Start command (already configured):
   `gunicorn app:app --bind 0.0.0.0:$PORT --workers=1 --threads=8 --timeout=120 --graceful-timeout=30`
4. Keep-Alive automatically pings `/api/ping` every 5 minutes using `RENDER_EXTERNAL_URL`.

## Deploy on Railway
- Ready out-of-the-box with `Procfile`, `nixpacks.toml` (Python 3.11 + Node.js 20), and `railway.json`.

## Background Music
- Place your preferred MP3 audio file at `static/bg.mp3` — the floating Music ON/OFF toggle button is built into every page.

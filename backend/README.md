# 一起开奖 · Backend

FastAPI admin + public API matching the Flutter app (`docs/API_CONTRACT.md`).

## Features

- **Admin UI** (`/admin/`) — app-matched red theme: games, draws, history, news, rules, modules, experts, scrape timer
- **Public API** — `/api/catalog`, `/api/draws/latest`, `/api/draws/{code}/history`, `/api/home/extras`
- **Crawl4AI link** — runs `D:\Projects\Crawl4AI\crawl_278250.py` for full crawl; light **latest sync** hits `278250.com` API every N minutes
- **SQLite** by default (`backend/data/cn_lottery.db`)

## Timer defaults

| Job | Default | Why |
|-----|---------|-----|
| Latest sync | **10 minutes** | Covers high-frequency games; safe for national lots |
| Full Crawl4AI | **24 hours** (or `0` = manual only) | Full history crawl is heavy |

Change anytime under **爬取 / 定时**.

## Run

```powershell
cd C:\Projects\CN_lottery\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.main
```

- Admin: http://127.0.0.1:8787/admin/ (Basic auth)
- API health: http://127.0.0.1:8787/api/health
- Flutter (LDPlayer): **我的 → 使用接口数据** + `http://127.0.0.1:8787` and `adb reverse tcp:8787 tcp:8787`

## Admin credentials

Defaults for local demo only: `admin` / `admin123`.

Before anything beyond localhost, copy `env.example` → `.env` and set a strong password:

```powershell
cd C:\Projects\CN_lottery\backend
copy env.example .env
# edit .env → CNLOTTERY_ADMIN_PASSWORD=...
```

Startup prints a warning if the password is still a known demo value. Public `/api/*` stays open for the APP.

## Env (optional)

See `env.example`. Common keys:

```
CNLOTTERY_SCRAPE_INTERVAL_MINUTES=10
CNLOTTERY_FULL_CRAWL_INTERVAL_HOURS=24
CNLOTTERY_CRAWL_SCRIPT=D:\Projects\Crawl4AI\crawl_278250.py
CNLOTTERY_SCRAPE_ROOT=C:\Scrapping\278250
CNLOTTERY_PORT=8787
CNLOTTERY_ADMIN_USERNAME=admin
CNLOTTERY_ADMIN_PASSWORD=admin123
CNLOTTERY_SYNC_CODES=
```

## First-time data

1. Open admin → **爬取 / 定时** → **从 Flutter fixtures 初始化**, or
2. **仅入库** if `C:\Scrapping\278250` already exists, or
3. **全量 Crawl4AI** then ingest automatically.

# 一起开奖 (CN Lottery APP)

Flutter mobile lottery-results APP. UI style referenced from [yiqicai.com](https://www.yiqicai.com/), redesigned for phone (not a website clone).

## Stack

- Flutter + Dart (`flutter_screenutil`)
- Backend FastAPI + SQLite (live API + admin)
- Crawl4AI / 278250 latest sync (near-real-time)

## Project layout

```
app/                 Flutter client
backend/             API + admin
Crawl4AI/            Full scrape script (crawl_278250.py)
Scrapping/278250/    Scrape cache / mock structure from 278250.com
dist/                Sideload APKs for phone testing
docs/                Plans / API contract
tools/               Helper scripts
```

## Dev workflow (Ubuntu → physical phone)

Emulator is unreliable in this VMware guest. Prefer:

1. Change code
2. Build release APK into `dist/`
3. Copy APK to your phone and install

```bash
# From repo root — optional API base = your PC LAN IP so the phone can reach backend
./tools/build_release_apk.sh http://192.168.x.x:8787

# Or default API_BASE (http://127.0.0.1:8787) then set 接口地址 in-app
./tools/build_release_apk.sh

adb install -r dist/cn_lottery-release.apk
```

On the phone (我的):

- **使用接口数据** = on
- **接口地址** = `http://<your-pc-lan-ip>:8787`
- **自动刷新** = 1/2/5/10 秒 (default **1s**)

## Backend (admin + live API)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# edit .env (see env.example) — paths already point at in-repo Crawl4AI / Scrapping
python -m app.main
# Admin: http://127.0.0.1:8787/admin/
```

### Near-real-time sync

- Latest sync default: **every 1 second** (was 10 minutes)
- Admin → 爬取 / 定时: **最新同步间隔（秒）**
- Env: `CNLOTTERY_SCRAPE_INTERVAL_SECONDS=1`
- Product focus: **六合彩** (HK6 / 澳门 / 新澳门 / …) synced and shown first
- Full Crawl4AI history job remains hourly/daily (default 24h, heavy)

`Scrapping/278250` holds the on-disk structure the crawler already produced (fixture / cache). The light timer hits 278250 `/latest` APIs and writes into that tree + SQLite for the app.

## Screens

- 首页 — latest draws + modules
- 开奖 — 全国彩 / 地方彩 + detail + history
- 走势 — charts from history
- 我的 — API toggle, refresh interval, cache clear, about

"""
Full crawler for https://278250.com/ (彩虹开奖网).

Scrapes every public JSON API surface:
  - game catalog / hot / index trend
  - full draw history (winnos) for every game
  - latest, miss stats, forecast, liveUrl per game
  - tip articles
  - site metadata (settings, marquee, about, business, adv, cs)

Output: D:\\Scrapping\\278250
Resume-safe via crawl-state.json
"""

from __future__ import annotations

import asyncio
import json
import os
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx


# ============================================================
# CONFIGURATION
# ============================================================

BASE_URL = "https://278250.com"
API_BASE = f"{BASE_URL}/api"

# Prefer in-repo Scrapping/278250 (Linux/Windows portable). Override with env.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_OUT = _REPO_ROOT / "Scrapping" / "278250"
OUTPUT_DIR = Path(os.environ.get("CNLOTTERY_SCRAPE_ROOT", str(_DEFAULT_OUT)))
DRAWS_DIR = OUTPUT_DIR / "draws"
LATEST_DIR = OUTPUT_DIR / "latest"
MISS_DIR = OUTPUT_DIR / "miss"
FORECAST_DIR = OUTPUT_DIR / "forecast"
LIVE_DIR = OUTPUT_DIR / "liveUrl"
ARTICLES_DIR = OUTPUT_DIR / "articles"
SITE_DIR = OUTPUT_DIR / "site"

GAMES_FILE = OUTPUT_DIR / "games.json"
GAMES_FLAT_FILE = OUTPUT_DIR / "games_flat.json"
MANIFEST_FILE = OUTPUT_DIR / "manifest.jsonl"
FAILED_FILE = OUTPUT_DIR / "failed.jsonl"
STATE_FILE = OUTPUT_DIR / "crawl-state.json"
SUMMARY_FILE = OUTPUT_DIR / "summary.json"

REQUEST_DELAY = 0.25
CONCURRENCY = 6
PAGE_LIMIT = 200
MAX_RETRIES = 4
TIMEOUT = httpx.Timeout(60.0, connect=30.0)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


# ============================================================
# HELPERS
# ============================================================

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_directories() -> None:
    for path in (
        OUTPUT_DIR,
        DRAWS_DIR,
        LATEST_DIR,
        MISS_DIR,
        FORECAST_DIR,
        LIVE_DIR,
        ARTICLES_DIR,
        SITE_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)


def append_jsonl(path: Path, data: Any) -> None:
    with path.open("a", encoding="utf-8") as f:
        if isinstance(data, list):
            for row in data:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        else:
            f.write(json.dumps(data, ensure_ascii=False) + "\n")


def save_json(path: Path, data: Any) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_state() -> dict:
    default = {
        "started_at": now_iso(),
        "completed_site": [],
        "completed_draw_pages": {},
        "draw_totals": {},
        "completed_latest": [],
        "completed_miss": [],
        "completed_forecast": [],
        "completed_live": [],
        "completed_game_articles": [],
        "completed_articles": [],
        "phases_done": [],
    }

    if not STATE_FILE.exists():
        return default

    try:
        with STATE_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        for key, value in default.items():
            data.setdefault(key, value)
        return data
    except Exception:
        print("WARNING: Could not read crawl-state.json; starting fresh state.")
        return default


def save_state(state: dict) -> None:
    state["updated_at"] = now_iso()
    save_json(STATE_FILE, state)


def flatten_games(grouped: list[dict]) -> list[dict]:
    flat: list[dict] = []
    for group in grouped:
        for game in group.get("games") or []:
            flat.append(
                {
                    "group_id": group.get("groupId"),
                    "group_name": group.get("groupName"),
                    "code": game.get("code"),
                    "name": game.get("name"),
                    "type": game.get("type"),
                    "icon": game.get("icon"),
                    "region": game.get("region"),
                }
            )
    return flat


class Crawler:
    def __init__(self) -> None:
        self.state = load_state()
        self.sem = asyncio.Semaphore(CONCURRENCY)
        self.client: httpx.AsyncClient | None = None
        self.lock = asyncio.Lock()

    async def __aenter__(self) -> "Crawler":
        self.client = httpx.AsyncClient(
            base_url=API_BASE,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain, */*",
                "Referer": f"{BASE_URL}/",
                "Origin": BASE_URL,
            },
            timeout=TIMEOUT,
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, *args) -> None:
        if self.client:
            await self.client.aclose()

    async def request_json(
        self,
        path: str,
        *,
        params: dict | None = None,
        label: str | None = None,
    ) -> dict | None:
        assert self.client is not None
        last_error = None

        for attempt in range(1, MAX_RETRIES + 1):
            async with self.sem:
                try:
                    response = await self.client.get(path, params=params)
                    content_type = response.headers.get("content-type", "")

                    if response.status_code >= 500:
                        raise httpx.HTTPStatusError(
                            f"server {response.status_code}",
                            request=response.request,
                            response=response,
                        )

                    if "application/json" not in content_type:
                        text = response.text[:200]
                        raise ValueError(
                            f"non-json response ({response.status_code}): {text}"
                        )

                    data = response.json()

                    if response.status_code >= 400:
                        # API often returns JSON error bodies; still useful to keep.
                        if isinstance(data, dict) and data.get("success") is False:
                            return data
                        raise httpx.HTTPStatusError(
                            f"http {response.status_code}",
                            request=response.request,
                            response=response,
                        )

                    await asyncio.sleep(REQUEST_DELAY)
                    return data

                except Exception as exc:
                    last_error = exc
                    wait = REQUEST_DELAY * attempt * 2
                    print(
                        f"  RETRY {attempt}/{MAX_RETRIES} "
                        f"{label or path}: {exc} (sleep {wait:.1f}s)"
                    )
                    await asyncio.sleep(wait)

        await self.record_failure(label or path, str(last_error))
        return None

    async def record_failure(self, target: str, error: str) -> None:
        async with self.lock:
            append_jsonl(
                FAILED_FILE,
                {
                    "target": target,
                    "error": error,
                    "timestamp": now_iso(),
                },
            )

    async def record_manifest(self, row: dict) -> None:
        async with self.lock:
            append_jsonl(MANIFEST_FILE, row)

    async def persist_state(self) -> None:
        async with self.lock:
            save_state(self.state)


# ============================================================
# PHASES
# ============================================================

async def phase_site(crawler: Crawler) -> None:
    print()
    print("PHASE 0: SITE METADATA")
    print()

    endpoints = {
        "settings": "settings",
        "marquee": "marquee",
        "aboutUs": "aboutUs",
        "business": "business",
        "adv": "adv",
        "cs": "cs",
        "hot": "game/hot",
        "indexTrend": "game/indexTrend",
    }

    done = set(crawler.state.get("completed_site") or [])

    for key, path in endpoints.items():
        if key in done:
            print(f"[SITE skip] {key}")
            continue

        print(f"[SITE] {key} <- /api/{path}")
        data = await crawler.request_json(path, label=f"site:{key}")
        if data is None:
            continue

        out = SITE_DIR / f"{key}.json"
        save_json(out, data)
        done.add(key)
        crawler.state["completed_site"] = sorted(done)
        await crawler.persist_state()
        await crawler.record_manifest(
            {
                "type": "site",
                "key": key,
                "path": str(out),
                "collected_at": now_iso(),
            }
        )

    crawler.state.setdefault("phases_done", [])
    if "site" not in crawler.state["phases_done"]:
        crawler.state["phases_done"].append("site")
    await crawler.persist_state()


async def phase_catalog(crawler: Crawler) -> list[dict]:
    print()
    print("PHASE 1: GAME CATALOG")
    print()

    data = await crawler.request_json("game", label="catalog:game")
    if not data or not data.get("success"):
        raise RuntimeError("Failed to fetch /api/game catalog")

    grouped = data.get("data") or []
    flat = flatten_games(grouped)

    save_json(GAMES_FILE, data)
    save_json(GAMES_FLAT_FILE, flat)

    print(f"Groups: {len(grouped)}")
    print(f"Games:  {len(flat)}")

    await crawler.record_manifest(
        {
            "type": "catalog",
            "groups": len(grouped),
            "games": len(flat),
            "path": str(GAMES_FILE),
            "collected_at": now_iso(),
        }
    )

    if "catalog" not in crawler.state.setdefault("phases_done", []):
        crawler.state["phases_done"].append("catalog")
    await crawler.persist_state()
    return flat


async def crawl_game_draws(crawler: Crawler, game: dict) -> dict:
    code = game["code"]
    name = game.get("name") or code
    out_file = DRAWS_DIR / f"{code}.jsonl"

    completed_pages: dict = crawler.state.setdefault("completed_draw_pages", {})
    start_page = int(completed_pages.get(code, 0)) + 1

    # First page (or resume probe) to learn totals.
    first = await crawler.request_json(
        f"game/{code}/winnos",
        params={"page": start_page, "limit": PAGE_LIMIT},
        label=f"winnos:{code}:p{start_page}",
    )

    if first is None:
        return {"code": code, "ok": False, "reason": "request_failed"}

    if first.get("success") is False:
        # Some codes may have no history.
        msg = first.get("message") or "no data"
        print(f"  [{code}] no draws: {msg}")
        completed_pages[code] = max(start_page - 1, 0)
        crawler.state.setdefault("draw_totals", {})[code] = {
            "total": 0,
            "totalPage": 0,
            "message": msg,
        }
        await crawler.persist_state()
        return {"code": code, "ok": True, "total": 0, "pages": 0}

    total = int(first.get("total") or 0)
    total_page = int(first.get("totalPage") or 0)
    now_page = int(first.get("nowPage") or start_page)
    rows = first.get("data") or []

    crawler.state.setdefault("draw_totals", {})[code] = {
        "total": total,
        "totalPage": total_page,
    }

    if start_page == 1 and out_file.exists():
        # Fresh full crawl for this code: rewrite file.
        out_file.unlink()

    written = 0

    def write_rows(batch: list[dict]) -> int:
        if not batch:
            return 0
        append_jsonl(
            out_file,
            [
                {
                    "code": code,
                    "name": name,
                    **row,
                    "collected_at": now_iso(),
                }
                for row in batch
            ],
        )
        return len(batch)

    written += write_rows(rows)
    completed_pages[code] = now_page
    await crawler.persist_state()
    print(
        f"  [{code}] page {now_page}/{total_page} "
        f"(+{len(rows)}, total={total})"
    )

    page = now_page + 1
    while page <= total_page:
        payload = await crawler.request_json(
            f"game/{code}/winnos",
            params={"page": page, "limit": PAGE_LIMIT},
            label=f"winnos:{code}:p{page}",
        )

        if payload is None:
            return {
                "code": code,
                "ok": False,
                "reason": f"failed_page_{page}",
                "written": written,
                "last_page": completed_pages.get(code),
            }

        if payload.get("success") is False:
            print(f"  [{code}] stop at page {page}: {payload.get('message')}")
            break

        rows = payload.get("data") or []
        if not rows:
            print(f"  [{code}] empty page {page}; stopping")
            break

        # Refresh total_page in case it grows during crawl.
        total_page = int(payload.get("totalPage") or total_page)
        total = int(payload.get("total") or total)

        written += write_rows(rows)
        completed_pages[code] = page
        crawler.state["draw_totals"][code] = {
            "total": total,
            "totalPage": total_page,
        }

        if page % 10 == 0 or page == total_page:
            await crawler.persist_state()
            print(
                f"  [{code}] page {page}/{total_page} "
                f"(+{len(rows)}, written={written})"
            )

        page += 1

    await crawler.persist_state()
    await crawler.record_manifest(
        {
            "type": "draws",
            "code": code,
            "name": name,
            "pages": completed_pages.get(code),
            "total": crawler.state["draw_totals"].get(code, {}).get("total"),
            "written": written,
            "path": str(out_file),
            "collected_at": now_iso(),
        }
    )

    return {
        "code": code,
        "ok": True,
        "total": crawler.state["draw_totals"].get(code, {}).get("total"),
        "pages": completed_pages.get(code),
        "written": written,
    }


async def phase_draws(crawler: Crawler, games: list[dict]) -> None:
    print()
    print("PHASE 2: FULL DRAW HISTORY (winnos)")
    print(f"Games: {len(games)} | page limit={PAGE_LIMIT} | concurrency={CONCURRENCY}")
    print()

    completed_pages = crawler.state.setdefault("completed_draw_pages", {})
    draw_totals = crawler.state.setdefault("draw_totals", {})

    pending = []
    for game in games:
        code = game["code"]
        done_page = int(completed_pages.get(code, 0))
        total_page = int((draw_totals.get(code) or {}).get("totalPage") or 0)
        if total_page and done_page >= total_page:
            print(f"[DRAWS skip] {code} already complete ({done_page}/{total_page})")
            continue
        pending.append(game)

    print(f"Pending games: {len(pending)}")

    # Sequential per game (pages are sequential); games one-by-one keeps
    # files consistent and resume simple. Concurrency is used inside HTTP layer
    # for later phases; history is the heavy part so keep it steady.
    for index, game in enumerate(pending, start=1):
        code = game["code"]
        print(f"[DRAWS {index}/{len(pending)}] {code} {game.get('name')}")
        result = await crawl_game_draws(crawler, game)
        if not result.get("ok"):
            print(f"  FAILED {code}: {result}")

    if "draws" not in crawler.state.setdefault("phases_done", []):
        crawler.state["phases_done"].append("draws")
    await crawler.persist_state()


async def fetch_and_store(
    crawler: Crawler,
    *,
    code: str,
    path: str,
    out_dir: Path,
    state_key: str,
    kind: str,
) -> bool:
    done = set(crawler.state.get(state_key) or [])
    if code in done:
        return True

    data = await crawler.request_json(path, label=f"{kind}:{code}")
    if data is None:
        return False

    out = out_dir / f"{code}.json"
    save_json(
        out,
        {
            "code": code,
            "collected_at": now_iso(),
            "response": data,
        },
    )
    done.add(code)
    crawler.state[state_key] = sorted(done)
    await crawler.persist_state()
    await crawler.record_manifest(
        {
            "type": kind,
            "code": code,
            "path": str(out),
            "success": bool(data.get("success", True)),
            "collected_at": now_iso(),
        }
    )
    return True


async def phase_game_extras(crawler: Crawler, games: list[dict]) -> None:
    print()
    print("PHASE 3: LATEST / MISS / FORECAST / LIVEURL")
    print()

    async def one(game: dict) -> None:
        code = game["code"]
        await fetch_and_store(
            crawler,
            code=code,
            path=f"game/{code}/latest",
            out_dir=LATEST_DIR,
            state_key="completed_latest",
            kind="latest",
        )
        await fetch_and_store(
            crawler,
            code=code,
            path=f"statistics/{code}/miss",
            out_dir=MISS_DIR,
            state_key="completed_miss",
            kind="miss",
        )
        await fetch_and_store(
            crawler,
            code=code,
            path=f"forecast/{code}",
            out_dir=FORECAST_DIR,
            state_key="completed_forecast",
            kind="forecast",
        )
        await fetch_and_store(
            crawler,
            code=code,
            path=f"game/{code}/liveUrl",
            out_dir=LIVE_DIR,
            state_key="completed_live",
            kind="liveUrl",
        )

        # Per-game article index (often empty).
        done_ga = set(crawler.state.get("completed_game_articles") or [])
        if code not in done_ga:
            data = await crawler.request_json(
                f"game/{code}/articles",
                label=f"game_articles:{code}",
            )
            if data is not None:
                out = ARTICLES_DIR / f"game_{code}.json"
                save_json(
                    out,
                    {
                        "code": code,
                        "collected_at": now_iso(),
                        "response": data,
                    },
                )
                done_ga.add(code)
                crawler.state["completed_game_articles"] = sorted(done_ga)
                await crawler.persist_state()

    # Run extras with bounded concurrency across games.
    queue: asyncio.Queue[dict | None] = asyncio.Queue()
    for game in games:
        await queue.put(game)
    for _ in range(CONCURRENCY):
        await queue.put(None)

    async def worker(worker_id: int) -> None:
        while True:
            game = await queue.get()
            if game is None:
                return
            code = game["code"]
            print(f"[EXTRA w{worker_id}] {code}")
            try:
                await one(game)
            except Exception as exc:
                print(f"  EXTRA ERROR {code}: {exc}")
                await crawler.record_failure(f"extra:{code}", traceback.format_exc())

    await asyncio.gather(*(worker(i + 1) for i in range(CONCURRENCY)))

    if "extras" not in crawler.state.setdefault("phases_done", []):
        crawler.state["phases_done"].append("extras")
    await crawler.persist_state()


async def phase_articles(crawler: Crawler) -> None:
    print()
    print("PHASE 4: ARTICLES")
    print()

    index = await crawler.request_json("article", label="articles:index")
    if index is None:
        print("Failed to fetch article index")
        return

    save_json(ARTICLES_DIR / "index.json", index)

    article_ids: list[int] = []
    for group in index.get("data") or []:
        for article in group.get("articles") or []:
            aid = article.get("id")
            if aid is not None:
                article_ids.append(int(aid))

    article_ids = sorted(set(article_ids))
    print(f"Article ids: {len(article_ids)}")

    done = set(crawler.state.get("completed_articles") or [])

    for index_i, aid in enumerate(article_ids, start=1):
        if str(aid) in done or aid in done:
            print(f"[ARTICLE skip] {aid}")
            continue

        print(f"[ARTICLE {index_i}/{len(article_ids)}] {aid}")
        data = await crawler.request_json(f"article/{aid}", label=f"article:{aid}")
        if data is None:
            continue

        out = ARTICLES_DIR / f"{aid}.json"
        save_json(
            out,
            {
                "id": aid,
                "collected_at": now_iso(),
                "response": data,
            },
        )
        done.add(str(aid))
        crawler.state["completed_articles"] = sorted(done)
        await crawler.persist_state()
        await crawler.record_manifest(
            {
                "type": "article",
                "id": aid,
                "path": str(out),
                "collected_at": now_iso(),
            }
        )

    if "articles" not in crawler.state.setdefault("phases_done", []):
        crawler.state["phases_done"].append("articles")
    await crawler.persist_state()


def write_summary(crawler: Crawler, games: list[dict]) -> None:
    draw_files = list(DRAWS_DIR.glob("*.jsonl"))
    summary = {
        "collected_at": now_iso(),
        "base_url": BASE_URL,
        "game_count": len(games),
        "phases_done": crawler.state.get("phases_done"),
        "draw_files": len(draw_files),
        "draw_totals": crawler.state.get("draw_totals"),
        "completed_latest": len(crawler.state.get("completed_latest") or []),
        "completed_miss": len(crawler.state.get("completed_miss") or []),
        "completed_forecast": len(crawler.state.get("completed_forecast") or []),
        "completed_live": len(crawler.state.get("completed_live") or []),
        "completed_articles": len(crawler.state.get("completed_articles") or []),
        "output_dir": str(OUTPUT_DIR),
    }
    save_json(SUMMARY_FILE, summary)


# ============================================================
# MAIN
# ============================================================

async def main() -> None:
    ensure_directories()

    print("=" * 70)
    print("278250.com FULL DATA COLLECTOR")
    print("=" * 70)
    print(f"Output: {OUTPUT_DIR}")
    print(f"API:    {API_BASE}")
    print(f"Delay:  {REQUEST_DELAY}s | Concurrency: {CONCURRENCY} | Page limit: {PAGE_LIMIT}")
    print("=" * 70)

    async with Crawler() as crawler:
        await phase_site(crawler)
        games = await phase_catalog(crawler)
        await phase_draws(crawler, games)
        await phase_game_extras(crawler, games)
        await phase_articles(crawler)
        write_summary(crawler, games)

    print()
    print("=" * 70)
    print("DONE")
    print(f"Output: {OUTPUT_DIR}")
    print(f"Summary: {SUMMARY_FILE}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())

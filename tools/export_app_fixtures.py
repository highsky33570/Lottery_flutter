"""Export compact Flutter assets from C:\\Scrapping\\278250.

Keeps catalog + latest for all games and the last N history rows per game.
Does NOT ship the full ~3M-draw scrape into the APK.
"""

from __future__ import annotations

import json
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

SCRAPE_ROOT = Path(r"C:\Scrapping\278250")
OUT_DIR = Path(r"C:\Projects\CN_lottery\app\assets\data")
HISTORY_LIMIT = 60

# Prefer these on Home chips / featured list (official-ish + popular).
HOME_FEATURED_CODES = [
    "FCSSQ",
    "CJDLT",
    "FC3D",
    "TCP3P5",
    "QXC",
    "FCKL8",
    "HK6",
    "JISUSSC",
    "TXFFC",
    "CA28",
]


def _latest_payload(code: str) -> dict | None:
    path = SCRAPE_ROOT / "latest" / f"{code}.json"
    if not path.exists():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    data = (raw.get("response") or {}).get("data") or {}
    win = data.get("latestWinno") or {}
    if not win.get("series") or not win.get("numbers"):
        return None
    return {
        "code": data.get("code") or code,
        "name": data.get("name") or code,
        "icon": data.get("icon"),
        "series": str(win["series"]),
        "numbers": str(win["numbers"]),
        "nextSeries": data.get("nextSeries"),
        "nextDate": data.get("nextDate"),
        "region": data.get("region"),
        "isVariant": bool(data.get("isVariant") or False),
    }


def _tail_jsonl(path: Path, limit: int) -> list[dict]:
    """Read last `limit` non-empty JSONL rows without loading whole file into RAM badly.

    For very large files we still scan once; 755MB total across games is OK for a one-shot export.
    """
    if not path.exists():
        return []
    buf: deque[dict] = deque(maxlen=limit)
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            buf.append(
                {
                    "series": str(row.get("series") or ""),
                    "numbers": str(row.get("numbers") or ""),
                    "winTime": row.get("winTime"),
                    "date": row.get("date"),
                }
            )
    # jsonl appears newest-first in samples; keep that order and take first N if needed.
    rows = list(buf)
    if rows and rows[0].get("winTime") and rows[-1].get("winTime"):
        # If file was appended oldest→newest, reverse so newest first.
        try:
            if rows[0]["winTime"] < rows[-1]["winTime"]:
                rows = list(reversed(rows))
        except TypeError:
            pass
    return rows[:limit]


def _news() -> list[dict]:
    items: list[dict] = []
    articles_dir = SCRAPE_ROOT / "articles"
    for path in sorted(articles_dir.glob("[0-9]*.json"))[:8]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        data = (raw.get("response") or {}).get("data") or raw.get("data") or raw
        if isinstance(data, dict):
            title = data.get("title") or data.get("name") or path.stem
            items.append({"id": path.stem, "title": str(title)})
    if not items:
        marquee = SCRAPE_ROOT / "site" / "marquee.json"
        if marquee.exists():
            raw = json.loads(marquee.read_text(encoding="utf-8"))
            data = raw.get("data") or []
            if isinstance(data, list):
                for i, row in enumerate(data[:6]):
                    if isinstance(row, dict):
                        items.append(
                            {
                                "id": str(row.get("id") or i),
                                "title": str(row.get("title") or row.get("content") or row),
                            }
                        )
                    else:
                        items.append({"id": str(i), "title": str(row)})
    return items


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    games_raw = json.loads((SCRAPE_ROOT / "games.json").read_text(encoding="utf-8"))
    groups = []
    flat_games = []
    for grp in games_raw.get("data") or []:
        games = []
        for g in grp.get("games") or []:
            item = {
                "code": g["code"],
                "name": g["name"],
                "type": g.get("type"),
                "icon": g.get("icon"),
                "region": g.get("region"),
                "groupId": grp["groupId"],
                "groupName": grp["groupName"],
            }
            games.append(item)
            flat_games.append(item)
        groups.append(
            {
                "id": grp["groupId"],
                "name": grp["groupName"],
                "games": [{"code": x["code"], "name": x["name"], "type": x["type"]} for x in games],
            }
        )

    latest_list = []
    history_bundle: dict[str, list] = {}
    missing_latest = []
    for g in flat_games:
        code = g["code"]
        latest = _latest_payload(code)
        if latest is None:
            missing_latest.append(code)
            continue
        history_rows = _tail_jsonl(SCRAPE_ROOT / "draws" / f"{code}.jsonl", HISTORY_LIMIT)
        history_bundle[code] = history_rows
        if history_rows:
            latest["winTime"] = history_rows[0].get("winTime")
            latest["date"] = history_rows[0].get("date")
        latest.update(
            {
                "type": g.get("type"),
                "groupId": g.get("groupId"),
                "groupName": g.get("groupName"),
            }
        )
        latest_list.append(latest)

    hot_raw = json.loads((SCRAPE_ROOT / "site" / "hot.json").read_text(encoding="utf-8"))
    hot_codes = [x["code"] for x in (hot_raw.get("data") or []) if isinstance(x, dict) and x.get("code")]

    featured = []
    by_code = {x["code"]: x for x in latest_list}
    for code in HOME_FEATURED_CODES + hot_codes:
        if code in by_code and code not in featured:
            featured.append(code)

    catalog = {
        "source": "278250",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "game_count": len(flat_games),
        "groups": groups,
        "games": flat_games,
        "homeFeaturedCodes": featured[:12],
        "hotCodes": hot_codes,
    }
    latest_doc = {
        "source": "278250",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": latest_list,
    }
    history_doc = {
        "source": "278250",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "limit": HISTORY_LIMIT,
        "items": history_bundle,
    }
    extras = {
        "source": "278250",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "news": _news(),
    }

    (OUT_DIR / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    (OUT_DIR / "latest.json").write_text(
        json.dumps(latest_doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    (OUT_DIR / "history_bundle.json").write_text(
        json.dumps(history_doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    (OUT_DIR / "home_extras.json").write_text(
        json.dumps(extras, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    hist_bytes = (OUT_DIR / "history_bundle.json").stat().st_size
    print("Wrote", OUT_DIR)
    print("games", len(flat_games), "latest", len(latest_list), "missing_latest", missing_latest)
    print("history games", len(history_bundle), "history_bundle_mb", round(hist_bytes / 1e6, 2))
    print("featured", featured[:12])


if __name__ == "__main__":
    main()

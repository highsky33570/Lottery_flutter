"""Ingest scrape root / Flutter fixtures into SQLite."""

from __future__ import annotations

import json
from collections import deque
from datetime import datetime
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .config import settings
from .models import Draw, LotteryGame, LotteryGroup, NewsItem, ScrapeSettings

NATIONAL = {"FCSSQ", "CJDLT", "FC3D", "TCP3P5", "QXC", "FCKL8"}
FEATURED = ["FCSSQ", "CJDLT", "FC3D", "TCP3P5", "QXC", "FCKL8", "HK6", "JISUSSC", "TXFFC", "CA28"]
SHORT = {
    "FCSSQ": "双色球",
    "CJDLT": "大乐透",
    "FC3D": "福彩3D",
    "TCP3P5": "排列3/5",
    "QXC": "七星彩",
    "FCKL8": "快乐8",
    "HK6": "香港⑥合彩",
}


def _find_pending_draw(db: Session, code: str, series: str) -> Draw | None:
    """SQL SELECT misses unflushed objects; scan the session first."""
    for obj in list(db.new) + list(db.dirty):
        if isinstance(obj, Draw) and obj.code == code and obj.series == series:
            return obj
    return None


def upsert_draw(
    db: Session,
    *,
    code: str,
    series: str,
    numbers: str,
    win_time: str | None = None,
    date_int: int | None = None,
    next_series: str | None = None,
    next_date: str | None = None,
    is_latest: bool = False,
    cache: dict[tuple[str, str], Draw] | None = None,
) -> Draw:
    """Insert-or-update a draw row; safe with pending session objects."""
    key = (code, series)
    draw = None
    if cache is not None and key in cache:
        draw = cache[key]
    if draw is None:
        draw = _find_pending_draw(db, code, series)
    if draw is None:
        draw = db.scalar(select(Draw).where(Draw.code == code, Draw.series == series))
    if draw is None:
        draw = Draw(code=code, series=series, numbers=numbers)
        db.add(draw)
    draw.numbers = numbers
    if win_time is not None:
        draw.win_time = win_time
    if date_int is not None:
        draw.date_int = date_int
    if next_series is not None:
        draw.next_series = next_series
    if next_date is not None:
        draw.next_date = next_date
    draw.is_latest = is_latest
    if cache is not None:
        cache[key] = draw
    return draw


def _tail_jsonl(path: Path, limit: int) -> list[dict]:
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
    rows = list(buf)
    if rows and rows[0].get("winTime") and rows[-1].get("winTime"):
        try:
            if rows[0]["winTime"] < rows[-1]["winTime"]:
                rows = list(reversed(rows))
        except TypeError:
            pass
    return rows[:limit]


def _latest_from_scrape(code: str, root: Path) -> dict | None:
    path = root / "latest" / f"{code}.json"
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
        "winTime": win.get("winTime"),
        "date": win.get("date"),
    }


def ingest_from_scrape(db: Session, root: Path | None = None, history_keep: int | None = None) -> dict:
    root = root or settings.scrape_root
    history_keep = history_keep or settings.history_keep
    games_path = root / "games.json"
    if not games_path.exists():
        raise FileNotFoundError(f"Missing scrape catalog: {games_path}")

    games_raw = json.loads(games_path.read_text(encoding="utf-8"))
    groups_payload = games_raw.get("data") or []

    # Upsert groups / games
    flat: list[dict] = []
    for grp in groups_payload:
        gid = int(grp["groupId"])
        gname = str(grp["groupName"])
        group = db.get(LotteryGroup, gid)
        if group is None:
            group = LotteryGroup(id=gid, name=gname, sort_order=gid)
            db.add(group)
        else:
            group.name = gname

        for g in grp.get("games") or []:
            code = g["code"]
            item = {
                "code": code,
                "name": g["name"],
                "type": g.get("type"),
                "icon": g.get("icon"),
                "region": g.get("region"),
                "groupId": gid,
                "groupName": gname,
            }
            flat.append(item)
            game = db.get(LotteryGame, code)
            if game is None:
                game = LotteryGame(
                    code=code,
                    name=g["name"],
                    short_name=SHORT.get(code),
                    type=g.get("type"),
                    icon=g.get("icon"),
                    region=g.get("region"),
                    group_id=gid,
                    is_national=code in NATIONAL,
                    is_featured=code in FEATURED,
                    enabled=True,
                )
                db.add(game)
            else:
                game.name = g["name"]
                game.type = g.get("type")
                game.icon = g.get("icon")
                game.region = g.get("region")
                game.group_id = gid

    db.flush()

    imported_latest = 0
    imported_history = 0
    for item in flat:
        code = item["code"]
        latest = _latest_from_scrape(code, root)
        hist = _tail_jsonl(root / "draws" / f"{code}.jsonl", history_keep)
        if latest is None and hist:
            latest = {
                "code": code,
                "name": item["name"],
                "icon": item.get("icon"),
                "series": hist[0]["series"],
                "numbers": hist[0]["numbers"],
                "winTime": hist[0].get("winTime"),
                "date": hist[0].get("date"),
            }
        if latest is None:
            continue

        db.execute(update(Draw).where(Draw.code == code).values(is_latest=False))
        cache: dict[tuple[str, str], Draw] = {}

        # history rows
        for row in hist:
            series = str(row.get("series") or "")
            numbers = str(row.get("numbers") or "")
            if not series or not numbers:
                continue
            before = cache.get((code, series))
            upsert_draw(
                db,
                code=code,
                series=series,
                numbers=numbers,
                win_time=row.get("winTime"),
                date_int=row.get("date"),
                is_latest=False,
                cache=cache,
            )
            if before is None and (code, series) in cache:
                imported_history += 1

        # latest row
        series = str(latest["series"])
        upsert_draw(
            db,
            code=code,
            series=series,
            numbers=str(latest["numbers"]),
            win_time=latest.get("winTime") or (hist[0].get("winTime") if hist else None),
            date_int=latest.get("date") or (hist[0].get("date") if hist else None),
            next_series=latest.get("nextSeries"),
            next_date=latest.get("nextDate"),
            is_latest=True,
            cache=cache,
        )
        imported_latest += 1
        db.flush()

        # trim old history beyond keep
        old_ids = list(
            db.scalars(
                select(Draw.id)
                .where(Draw.code == code)
                .order_by(Draw.date_int.desc().nullslast(), Draw.id.desc())
                .offset(history_keep)
            ).all()
        )
        if old_ids:
            db.execute(delete(Draw).where(Draw.id.in_(old_ids)))
            db.flush()

    # news from articles / marquee
    news_items: list[dict] = []
    articles_dir = root / "articles"
    if articles_dir.exists():
        for path in sorted(articles_dir.glob("[0-9]*.json"))[:20]:
            raw = json.loads(path.read_text(encoding="utf-8"))
            data = (raw.get("response") or {}).get("data") or raw.get("data") or raw
            if isinstance(data, dict):
                title = data.get("title") or data.get("name") or path.stem
                news_items.append({"id": path.stem, "title": str(title)})
    if not news_items:
        marquee = root / "site" / "marquee.json"
        if marquee.exists():
            raw = json.loads(marquee.read_text(encoding="utf-8"))
            data = raw.get("data") or []
            if isinstance(data, list):
                for i, row in enumerate(data[:12]):
                    if isinstance(row, dict):
                        news_items.append(
                            {
                                "id": str(row.get("id") or i),
                                "title": str(row.get("title") or row.get("content") or row),
                            }
                        )

    for i, n in enumerate(news_items):
        item = db.get(NewsItem, n["id"])
        if item is None:
            db.add(NewsItem(id=n["id"], title=n["title"], sort_order=i, published=True))
        else:
            item.title = n["title"]
            item.sort_order = i
            item.published = True

    ss = db.get(ScrapeSettings, 1)
    if ss is None:
        ss = ScrapeSettings(id=1)
        db.add(ss)
    ss.last_ingest_at = datetime.utcnow()
    ss.last_status = f"ingest ok · games={len(flat)} · latest={imported_latest}"
    ss.last_error = None
    db.commit()
    return {
        "games": len(flat),
        "latest_upserts": imported_latest,
        "history_inserts": imported_history,
        "news": len(news_items),
    }


def ingest_from_fixtures(db: Session, fixtures_dir: Path | None = None) -> dict:
    """Bootstrap DB from Flutter asset fixtures when scrape root is empty."""
    fixtures_dir = fixtures_dir or settings.fixtures_dir
    catalog = json.loads((fixtures_dir / "catalog.json").read_text(encoding="utf-8"))
    latest_doc = json.loads((fixtures_dir / "latest.json").read_text(encoding="utf-8"))
    history_doc = json.loads((fixtures_dir / "history_bundle.json").read_text(encoding="utf-8"))
    extras = json.loads((fixtures_dir / "home_extras.json").read_text(encoding="utf-8"))

    featured = set(catalog.get("homeFeaturedCodes") or FEATURED)

    for grp in catalog.get("groups") or []:
        gid = int(grp["id"])
        group = db.get(LotteryGroup, gid)
        if group is None:
            db.add(LotteryGroup(id=gid, name=grp["name"], sort_order=gid))
        else:
            group.name = grp["name"]

    db.flush()

    game_rows = catalog.get("games") or []
    if not game_rows:
        for grp in catalog.get("groups") or []:
            gid = int(grp["id"])
            for g in grp.get("games") or []:
                game_rows.append(
                    {
                        **g,
                        "groupId": gid,
                        "groupName": grp["name"],
                    }
                )

    for g in game_rows:
        code = g["code"]
        gid = int(g.get("groupId") or 0)
        game = db.get(LotteryGame, code)
        if game is None:
            db.add(
                LotteryGame(
                    code=code,
                    name=g["name"],
                    short_name=SHORT.get(code),
                    type=g.get("type"),
                    icon=g.get("icon"),
                    region=g.get("region"),
                    group_id=gid,
                    is_national=code in NATIONAL,
                    is_featured=code in featured,
                )
            )
        else:
            game.name = g["name"]
            game.type = g.get("type") or game.type
            game.icon = g.get("icon") or game.icon
            game.region = g.get("region") or game.region
            game.group_id = gid or game.group_id
            game.is_featured = code in featured

    db.flush()

    by_code_latest = {x["code"]: x for x in (latest_doc.get("items") or []) if x.get("code")}
    history_items = history_doc.get("items") or {}

    for code, rows in history_items.items():
        db.execute(update(Draw).where(Draw.code == code).values(is_latest=False))
        seen: dict[str, Draw] = {}
        for row in rows:
            series = str(row.get("series") or "")
            numbers = str(row.get("numbers") or "")
            if not series or not numbers:
                continue
            existing = seen.get(series) or db.scalar(
                select(Draw).where(Draw.code == code, Draw.series == series)
            )
            if existing is None:
                existing = Draw(
                    code=code,
                    series=series,
                    numbers=numbers,
                    win_time=row.get("winTime"),
                    date_int=row.get("date"),
                )
                db.add(existing)
            else:
                existing.numbers = numbers
                existing.win_time = row.get("winTime")
                existing.date_int = row.get("date")
            seen[series] = existing

        latest = by_code_latest.get(code)
        if latest:
            series = str(latest["series"])
            draw = seen.get(series) or db.scalar(
                select(Draw).where(Draw.code == code, Draw.series == series)
            )
            if draw is None:
                draw = Draw(code=code, series=series, numbers=str(latest["numbers"]))
                db.add(draw)
            draw.numbers = str(latest["numbers"])
            draw.next_series = latest.get("nextSeries")
            draw.next_date = latest.get("nextDate")
            draw.win_time = latest.get("winTime") or draw.win_time
            draw.date_int = latest.get("date") or draw.date_int
            draw.is_latest = True
        db.flush()

    for i, n in enumerate(extras.get("news") or []):
        nid = str(n.get("id") or i)
        title = str(n.get("title") or "")
        if not title:
            continue
        item = db.get(NewsItem, nid)
        if item is None:
            db.add(NewsItem(id=nid, title=title, sort_order=i, published=True))
        else:
            item.title = title

    ss = db.get(ScrapeSettings, 1) or ScrapeSettings(id=1)
    ss.last_ingest_at = datetime.utcnow()
    ss.last_status = "seeded from Flutter fixtures"
    db.merge(ss)
    db.commit()
    from sqlalchemy import func

    return {
        "source": "fixtures",
        "games": db.scalar(select(func.count()).select_from(LotteryGame)) or 0,
    }

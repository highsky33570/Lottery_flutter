"""Scrape orchestration: light latest sync + full Crawl4AI subprocess."""

from __future__ import annotations

import asyncio
import json
import subprocess
import traceback
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .config import settings
from .ingest import ingest_from_scrape, upsert_draw
from .models import Draw, LotteryGame, LotteryGroup, ScrapeJob, ScrapeSettings

API_BASE = "https://278250.com/api"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
LATEST_CONCURRENCY = 16
# 六合彩 first — client priority over traditional mainland draws.
MARK_SIX_FIRST = {
    "HK6",
    "MOLHC",
    "NMOLHC",
    "TWLHC",
    "SGTOTOLHC",
    "JISULHC",
    "HELLHC",
    "TCGLHC",
    "TCSLHC",
}
NATIONAL_FIRST = MARK_SIX_FIRST | {
    "FCSSQ",
    "CJDLT",
    "FC3D",
    "TCP3P5",
    "QXC",
    "FCKL8",
    "HK6",
}

# 278250 /latest often omits winTime/date now. Infer previous draw from nextDate + schedule.
# Weekdays are China-local (Mon=0 … Sun=6).
DRAW_WEEKDAYS: dict[str, set[int]] = {
    "FCSSQ": {1, 3, 6},  # 二、四、日
    "CJDLT": {0, 2, 5},  # 一、三、六
    "QXC": {1, 4, 6},  # 二、五、日
    "FC3D": {0, 1, 2, 3, 4, 5, 6},
    "FCKL8": {0, 1, 2, 3, 4, 5, 6},
    "TCP3P5": {0, 1, 2, 3, 4, 5, 6},
    "QLC": {0, 2, 4},  # 一、三、五
    "HK6": {1, 3, 5},  # 二、四、六 (approx)
}
CHINA_TZ = timezone(timedelta(hours=8))


def infer_win_from_next(code: str, next_date: str | None) -> tuple[str | None, int | None]:
    """Estimate last draw winTime/dateYmd from nextDate when API omits them."""
    if not next_date:
        return None, None
    try:
        nxt = datetime.fromisoformat(str(next_date).replace("Z", "+00:00"))
    except ValueError:
        return None, None
    if nxt.tzinfo is None:
        nxt = nxt.replace(tzinfo=timezone.utc)

    days = DRAW_WEEKDAYS.get(code)
    if days is None:
        return None, None

    # Walk calendar days before nextDate, keep the same UTC clock as nextDate.
    day = (nxt.astimezone(timezone.utc) - timedelta(days=1)).date()
    for _ in range(16):
        candidate = datetime(
            day.year,
            day.month,
            day.day,
            nxt.astimezone(timezone.utc).hour,
            nxt.astimezone(timezone.utc).minute,
            nxt.astimezone(timezone.utc).second,
            tzinfo=timezone.utc,
        )
        china = candidate.astimezone(CHINA_TZ)
        if china.weekday() in days and candidate < nxt:
            iso = candidate.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            ymd = int(china.strftime("%Y%m%d"))
            return iso, ymd
        day -= timedelta(days=1)
    return None, None


def _normalize_latest_row(row: dict) -> dict:
    win_time = row.get("winTime") or None
    date_int = row.get("date") if isinstance(row.get("date"), int) else None
    if not win_time or not date_int:
        inferred_t, inferred_d = infer_win_from_next(row["code"], row.get("nextDate"))
        if not win_time:
            win_time = inferred_t
        if not date_int:
            date_int = inferred_d
    row["winTime"] = win_time
    row["date"] = date_int
    return row


def _job_start(db: Session, kind: str) -> ScrapeJob:
    job = ScrapeJob(kind=kind, status="running", started_at=datetime.utcnow())
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def _job_finish(db: Session, job_id: int, status: str, message: str) -> None:
    try:
        db.rollback()
    except Exception:
        pass
    job = db.get(ScrapeJob, job_id)
    if job:
        job.status = status
        job.message = message
        job.finished_at = datetime.utcnow()
    ss = db.get(ScrapeSettings, 1)
    if ss is None:
        ss = ScrapeSettings(id=1)
        db.add(ss)
    ss.last_status = message
    if status == "ok":
        ss.last_error = None
        if job and job.kind == "latest":
            ss.last_latest_at = datetime.utcnow()
        if job and job.kind == "full":
            ss.last_full_at = datetime.utcnow()
        if job and job.kind == "ingest":
            ss.last_ingest_at = datetime.utcnow()
    else:
        ss.last_error = message
    db.commit()


def _upsert_catalog(db: Session, cat_json: dict) -> int:
    """Light catalog upsert (no history) so new games appear without full ingest."""
    groups_payload = cat_json.get("data") or []
    count = 0
    for grp in groups_payload:
        gid = int(grp.get("groupId") or 0)
        gname = str(grp.get("groupName") or "")
        if not gid:
            continue
        group = db.get(LotteryGroup, gid)
        if group is None:
            db.add(LotteryGroup(id=gid, name=gname, sort_order=gid))
        else:
            group.name = gname
        for g in grp.get("games") or []:
            code = str(g.get("code") or "")
            if not code:
                continue
            game = db.get(LotteryGame, code)
            if game is None:
                db.add(
                    LotteryGame(
                        code=code,
                        name=str(g.get("name") or code),
                        type=g.get("type"),
                        icon=g.get("icon"),
                        region=g.get("region"),
                        group_id=gid,
                        is_national=code in NATIONAL_FIRST,
                        enabled=True,
                    )
                )
            else:
                game.name = str(g.get("name") or game.name)
                game.type = g.get("type") or game.type
                game.icon = g.get("icon") or game.icon
                game.group_id = gid
            count += 1
    db.flush()
    return count


async def _fetch_one_latest(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    code: str,
    latest_dir,
) -> dict | None:
    async with sem:
        try:
            res = await client.get(f"{API_BASE}/game/{code}/latest")
            if res.status_code != 200:
                return None
            payload = res.json()
            latest_dir.mkdir(parents=True, exist_ok=True)
            (latest_dir / f"{code}.json").write_text(
                json.dumps(
                    {"collected_at": datetime.utcnow().isoformat(), "response": payload},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            data = (payload.get("data") if isinstance(payload, dict) else None) or payload
            if not isinstance(data, dict):
                return None
            win = data.get("latestWinno") or {}
            series = str(win.get("series") or "")
            numbers = str(win.get("numbers") or "")
            if not series or not numbers:
                return None
            return _normalize_latest_row(
                {
                    "code": code,
                    "series": series,
                    "numbers": numbers,
                    "winTime": win.get("winTime"),
                    "date": win.get("date") if isinstance(win.get("date"), int) else None,
                    "nextSeries": data.get("nextSeries"),
                    "nextDate": data.get("nextDate"),
                }
            )
        except Exception:
            return None


async def sync_latest_from_api(db: Session) -> dict:
    """Fast path: parallel latest pull for all enabled games (no full history ingest)."""
    job = _job_start(db, "latest")
    updated = 0
    started = datetime.utcnow()
    try:
        async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": UA}) as client:
            cat = await client.get(f"{API_BASE}/game")
            cat.raise_for_status()
            cat_json = cat.json()
            settings.scrape_root.mkdir(parents=True, exist_ok=True)
            (settings.scrape_root / "games.json").write_text(
                json.dumps(cat_json, ensure_ascii=False), encoding="utf-8"
            )

            _upsert_catalog(db, cat_json)
            db.commit()

            codes: list[str] = []
            for grp in cat_json.get("data") or []:
                for g in grp.get("games") or []:
                    if g.get("code"):
                        codes.append(str(g["code"]))

            db_codes = list(db.scalars(select(LotteryGame.code).where(LotteryGame.enabled.is_(True))))
            if db_codes:
                codes = [str(c) for c in db_codes]

            ss = db.get(ScrapeSettings, 1)
            scope = (ss.sync_scope if ss and ss.sync_scope else "all").strip().lower()
            custom_raw = (ss.sync_codes if ss and ss.sync_codes else "") or settings.sync_codes
            custom = {c.strip().upper() for c in custom_raw.replace(";", ",").split(",") if c.strip()}

            if scope == "national":
                codes = [c for c in codes if c in NATIONAL_FIRST]
            elif scope == "custom":
                if custom:
                    codes = [c for c in codes if c.upper() in custom]
                else:
                    codes = []

            # National / featured first so UI-critical games finish sooner.
            codes = sorted(
                codes,
                key=lambda c: (
                    0 if c in MARK_SIX_FIRST else 1 if c in NATIONAL_FIRST else 2,
                    c,
                ),
            )
            scope_label = scope if scope != "custom" else f"custom({len(codes)})"

            latest_dir = settings.scrape_root / "latest"
            sem = asyncio.Semaphore(LATEST_CONCURRENCY)
            results = await asyncio.gather(
                *[_fetch_one_latest(client, sem, code, latest_dir) for code in codes]
            )

        known = {c for c in db.scalars(select(LotteryGame.code)).all()}
        for row in results:
            if not row or row["code"] not in known:
                continue
            code = row["code"]
            db.execute(update(Draw).where(Draw.code == code).values(is_latest=False))
            upsert_draw(
                db,
                code=code,
                series=row["series"],
                numbers=row["numbers"],
                win_time=row.get("winTime"),
                date_int=row.get("date"),
                next_series=row.get("nextSeries"),
                next_date=row.get("nextDate"),
                is_latest=True,
            )
            updated += 1
        db.commit()

        elapsed = (datetime.utcnow() - started).total_seconds()
        msg = (
            f"latest sync ok · updated={updated}/{len(codes)} · {elapsed:.1f}s · "
            f"scope={scope_label} · parallel={LATEST_CONCURRENCY}"
        )
        _job_finish(db, job.id, "ok", msg)
        return {"updated": updated, "message": msg, "seconds": elapsed}
    except Exception as exc:
        try:
            db.rollback()
        except Exception:
            pass
        _job_finish(db, job.id, "error", f"{exc}\n{traceback.format_exc()[-500:]}")
        raise


def run_full_crawl(db: Session) -> dict:
    job = _job_start(db, "full")
    script = settings.crawl_script
    if not script.exists():
        _job_finish(db, job.id, "error", f"Crawl script missing: {script}")
        raise FileNotFoundError(script)

    try:
        proc = subprocess.run(
            [settings.python_exe, str(script)],
            cwd=str(script.parent),
            capture_output=True,
            text=True,
            timeout=None,
        )
        if proc.returncode != 0:
            msg = f"crawl exit {proc.returncode}\n{proc.stderr[-2000:]}"
            _job_finish(db, job.id, "error", msg)
            raise RuntimeError(msg)

        stats = ingest_from_scrape(db)
        msg = f"full crawl + ingest ok · {stats}"
        _job_finish(db, job.id, "ok", msg)
        return {"stats": stats, "message": msg}
    except Exception as exc:
        try:
            db.rollback()
        except Exception:
            pass
        _job_finish(db, job.id, "error", str(exc))
        raise


def run_ingest_only(db: Session) -> dict:
    job = _job_start(db, "ingest")
    try:
        if settings.scrape_root.joinpath("games.json").exists():
            stats = ingest_from_scrape(db)
        else:
            from .ingest import ingest_from_fixtures

            stats = ingest_from_fixtures(db)
        msg = f"ingest ok · {stats}"
        _job_finish(db, job.id, "ok", msg)
        return {"stats": stats, "message": msg}
    except Exception as exc:
        try:
            db.rollback()
        except Exception:
            pass
        _job_finish(db, job.id, "error", str(exc))
        raise

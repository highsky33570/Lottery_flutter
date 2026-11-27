from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .config import settings
from .db import SessionLocal
from .models import ScrapeSettings
from .scraper import run_full_crawl, sync_latest_from_api

scheduler = BackgroundScheduler()


def _settings_row():
    db = SessionLocal()
    try:
        ss = db.get(ScrapeSettings, 1)
        if ss is None:
            ss = ScrapeSettings(
                id=1,
                enabled=settings.scrape_enabled,
                interval_minutes=max(1, settings.scrape_interval_seconds // 60),
                interval_seconds=settings.scrape_interval_seconds,
                full_crawl_hours=settings.full_crawl_interval_hours,
            )
            db.add(ss)
            db.commit()
            db.refresh(ss)
        seconds = int(getattr(ss, "interval_seconds", 0) or 0)
        if seconds <= 0:
            minutes = int(ss.interval_minutes or settings.scrape_interval_minutes or 10)
            seconds = max(1, minutes * 60)
        return ss.enabled, max(1, seconds), ss.full_crawl_hours
    finally:
        db.close()


def job_latest() -> None:
    enabled, _, _ = _settings_row()
    if not enabled:
        return
    db = SessionLocal()
    try:
        import asyncio

        asyncio.run(sync_latest_from_api(db))
    except Exception as exc:
        print(f"[scheduler] latest failed: {exc}")
    finally:
        db.close()


def job_full() -> None:
    enabled, _, hours = _settings_row()
    if not enabled or hours <= 0:
        return
    db = SessionLocal()
    try:
        run_full_crawl(db)
    except Exception as exc:
        print(f"[scheduler] full crawl failed: {exc}")
    finally:
        db.close()


def start_scheduler() -> None:
    enabled, seconds, hours = _settings_row()
    scheduler.add_job(
        job_latest,
        IntervalTrigger(seconds=seconds),
        id="latest_sync",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    if hours and hours > 0:
        scheduler.add_job(
            job_full,
            IntervalTrigger(hours=hours),
            id="full_crawl",
            replace_existing=True,
            max_instances=1,
        )
    if not scheduler.running:
        scheduler.start()
    print(f"[scheduler] latest every {seconds}s · full every {hours}h · enabled={enabled}")


def reschedule_from_db() -> None:
    enabled, seconds, hours = _settings_row()
    if scheduler.get_job("latest_sync"):
        scheduler.reschedule_job("latest_sync", trigger=IntervalTrigger(seconds=seconds))
    else:
        scheduler.add_job(
            job_latest,
            IntervalTrigger(seconds=seconds),
            id="latest_sync",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
    if hours and hours > 0:
        if scheduler.get_job("full_crawl"):
            scheduler.reschedule_job("full_crawl", trigger=IntervalTrigger(hours=hours))
        else:
            scheduler.add_job(
                job_full,
                IntervalTrigger(hours=hours),
                id="full_crawl",
                replace_existing=True,
            )
    elif scheduler.get_job("full_crawl"):
        scheduler.remove_job("full_crawl")
    print(f"[scheduler] rescheduled · latest={seconds}s full={hours}h enabled={enabled}")

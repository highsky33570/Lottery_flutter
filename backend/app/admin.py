from __future__ import annotations

import asyncio
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from .auth import (
    login_user,
    logout_user,
    redirect_if_logged_in,
    require_admin,
    verify_credentials,
)
from .config import settings
from .db import get_db
from .ingest import ingest_from_fixtures
from .models import (
    AppModule,
    Draw,
    ExpertPost,
    LiveSession,
    LotteryGame,
    NewsItem,
    PlayRule,
    ScrapeJob,
    ScrapeSettings,
)
from .paths import templates_dir
from .scheduler import reschedule_from_db
from .scraper import run_full_crawl, run_ingest_only, sync_latest_from_api

# Public login routes + protected admin routes (session cookie, not Basic Auth modal).
router = APIRouter(prefix="/admin")
protected = APIRouter(dependencies=[Depends(require_admin)])
templates = Jinja2Templates(directory=str(templates_dir()))


def _safe_next(raw: str | None) -> str:
    value = (raw or "/admin/").strip() or "/admin/"
    if not value.startswith("/admin") or value.startswith("//") or value.startswith("/admin/login"):
        return "/admin/"
    return value


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = "/admin/", error: str = ""):
    bounced = redirect_if_logged_in(request, _safe_next(next))
    if bounced:
        return bounced
    return templates.TemplateResponse(
        request,
        "login.html",
        {"error": error, "next": _safe_next(next), "username": ""},
    )


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form("/admin/"),
):
    if verify_credentials(username, password):
        login_user(request)
        return RedirectResponse(_safe_next(next), status_code=303)
    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "error": "用户名或密码错误",
            "next": _safe_next(next),
            "username": username,
        },
        status_code=401,
    )


@router.get("/logout")
def logout(request: Request):
    logout_user(request)
    return RedirectResponse("/admin/login", status_code=303)


def _flash_redirect(url: str, msg: str) -> RedirectResponse:
    return RedirectResponse(f"{url}?flash={quote(msg)}", status_code=303)


def _scrape_settings(db: Session) -> ScrapeSettings:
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
        return ss
    # Upgrade leftover slow defaults (10 min / 15s) to ~1s near-real-time.
    seconds = int(getattr(ss, "interval_seconds", 0) or 0)
    if seconds <= 0 or seconds >= 15:
        ss.interval_seconds = max(1, settings.scrape_interval_seconds)
        ss.interval_minutes = max(1, (ss.interval_seconds + 59) // 60)
        db.commit()
        db.refresh(ss)
    return ss


@protected.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    stats = {
        "games": db.scalar(select(func.count()).select_from(LotteryGame)) or 0,
        "latest": db.scalar(select(func.count()).select_from(Draw).where(Draw.is_latest.is_(True))) or 0,
        "history": db.scalar(select(func.count()).select_from(Draw)) or 0,
        "news": db.scalar(select(func.count()).select_from(NewsItem)) or 0,
    }
    recent = db.scalars(
        select(Draw)
        .where(Draw.is_latest.is_(True))
        .options(joinedload(Draw.game))
        .limit(12)
    ).unique().all()
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "title": "总览",
            "section": "dashboard",
            "stats": stats,
            "recent": recent,
            "scrape": _scrape_settings(db),
            "flash": request.query_params.get("flash"),
        },
    )


@protected.get("/games", response_class=HTMLResponse)
def games(request: Request, q: str = "", db: Session = Depends(get_db)):
    stmt = select(LotteryGame).options(joinedload(LotteryGame.group)).order_by(LotteryGame.group_id, LotteryGame.code)
    rows = db.scalars(stmt).unique().all()
    if q:
        ql = q.lower()
        rows = [g for g in rows if ql in g.code.lower() or ql in g.name.lower() or ql in (g.short_name or "").lower()]
    return templates.TemplateResponse(
        "games.html",
        {"request": request, "title": "彩种 / 分组", "section": "games", "games": rows, "q": q, "flash": request.query_params.get("flash")},
    )


@protected.get("/games/{code}", response_class=HTMLResponse)
def game_edit(code: str, request: Request, db: Session = Depends(get_db)):
    game = db.get(LotteryGame, code)
    if not game:
        return _flash_redirect("/admin/games", "彩种不存在")
    return templates.TemplateResponse(
        "game_edit.html",
        {"request": request, "title": f"编辑 {code}", "section": "games", "game": game, "flash": request.query_params.get("flash")},
    )


@protected.post("/games/{code}")
def game_save(
    code: str,
    name: str = Form(...),
    short_name: str = Form(""),
    type: str = Form(""),
    schedule_hint: str = Form(""),
    icon: str = Form(""),
    is_national: str | None = Form(None),
    is_featured: str | None = Form(None),
    enabled: str | None = Form(None),
    db: Session = Depends(get_db),
):
    game = db.get(LotteryGame, code)
    if not game:
        return _flash_redirect("/admin/games", "彩种不存在")
    game.name = name
    game.short_name = short_name or None
    game.type = type or None
    game.schedule_hint = schedule_hint or None
    game.icon = icon or None
    game.is_national = is_national is not None
    game.is_featured = is_featured is not None
    game.enabled = enabled is not None
    db.commit()
    return _flash_redirect(f"/admin/games/{code}", "已保存")


@protected.get("/draws", response_class=HTMLResponse)
def draws(request: Request, code: str = "", db: Session = Depends(get_db)):
    games = db.scalars(select(LotteryGame).order_by(LotteryGame.code)).all()
    stmt = select(Draw).where(Draw.is_latest.is_(True)).order_by(Draw.code)
    if code:
        stmt = select(Draw).where(Draw.code == code, Draw.is_latest.is_(True))
    rows = db.scalars(stmt.limit(200)).all()
    return templates.TemplateResponse(
        "draws.html",
        {"request": request, "title": "开奖结果", "section": "draws", "draws": rows, "games": games, "code": code, "flash": request.query_params.get("flash")},
    )


@protected.get("/draws/{draw_id}", response_class=HTMLResponse)
def draw_edit(draw_id: int, request: Request, db: Session = Depends(get_db)):
    draw = db.get(Draw, draw_id)
    if not draw:
        return _flash_redirect("/admin/draws", "记录不存在")
    return templates.TemplateResponse(
        "draw_edit.html",
        {"request": request, "title": f"编辑开奖 #{draw_id}", "section": "draws", "draw": draw, "flash": request.query_params.get("flash")},
    )


@protected.post("/draws/{draw_id}")
def draw_save(
    draw_id: int,
    series: str = Form(...),
    numbers: str = Form(...),
    win_time: str = Form(""),
    next_series: str = Form(""),
    next_date: str = Form(""),
    first_prize_count: str = Form(""),
    prize_pool: str = Form(""),
    sales: str = Form(""),
    is_latest: str | None = Form(None),
    db: Session = Depends(get_db),
):
    draw = db.get(Draw, draw_id)
    if not draw:
        return _flash_redirect("/admin/draws", "记录不存在")
    draw.series = series
    draw.numbers = numbers
    draw.win_time = win_time or None
    draw.next_series = next_series or None
    draw.next_date = next_date or None
    draw.first_prize_count = first_prize_count or None
    draw.prize_pool = prize_pool or None
    draw.sales = sales or None
    if is_latest is not None:
        db.execute(update(Draw).where(Draw.code == draw.code).values(is_latest=False))
        draw.is_latest = True
    else:
        draw.is_latest = False
    db.commit()
    return _flash_redirect(f"/admin/draws/{draw_id}", "已保存")


@protected.get("/history", response_class=HTMLResponse)
def history(request: Request, code: str = "", db: Session = Depends(get_db)):
    games = db.scalars(select(LotteryGame).order_by(LotteryGame.code)).all()
    if not code and games:
        code = games[0].code
    rows = []
    if code:
        rows = db.scalars(
            select(Draw).where(Draw.code == code).order_by(Draw.date_int.desc().nullslast(), Draw.id.desc()).limit(200)
        ).all()
    return templates.TemplateResponse(
        "history.html",
        {"request": request, "title": "历史开奖", "section": "history", "games": games, "code": code, "rows": rows, "flash": request.query_params.get("flash")},
    )


@protected.post("/history/add")
def history_add(
    code: str = Form(...),
    series: str = Form(...),
    numbers: str = Form(...),
    win_time: str = Form(""),
    db: Session = Depends(get_db),
):
    db.add(Draw(code=code, series=series, numbers=numbers, win_time=win_time or None, is_latest=False))
    db.commit()
    return _flash_redirect(f"/admin/history?code={quote(code)}", "已新增")


@protected.post("/history/{draw_id}/delete")
def history_delete(draw_id: int, db: Session = Depends(get_db)):
    draw = db.get(Draw, draw_id)
    code = draw.code if draw else ""
    if draw:
        db.delete(draw)
        db.commit()
    return _flash_redirect(f"/admin/history?code={quote(code)}", "已删除")


@protected.get("/news", response_class=HTMLResponse)
def news(request: Request, db: Session = Depends(get_db)):
    rows = db.scalars(select(NewsItem).order_by(NewsItem.sort_order, NewsItem.id)).all()
    return templates.TemplateResponse(
        "news.html",
        {"request": request, "title": "资讯", "section": "news", "news": rows, "flash": request.query_params.get("flash")},
    )


@protected.post("/news/add")
def news_add(id: str = Form(...), title: str = Form(...), db: Session = Depends(get_db)):
    db.merge(NewsItem(id=id, title=title, published=True))
    db.commit()
    return _flash_redirect("/admin/news", "已新增")


@protected.post("/news/{nid}")
def news_save(nid: str, title: str = Form(...), published: str | None = Form(None), db: Session = Depends(get_db)):
    item = db.get(NewsItem, nid)
    if item:
        item.title = title
        item.published = published is not None
        db.commit()
    return _flash_redirect("/admin/news", "已保存")


@protected.post("/news/{nid}/delete")
def news_delete(nid: str, db: Session = Depends(get_db)):
    item = db.get(NewsItem, nid)
    if item:
        db.delete(item)
        db.commit()
    return _flash_redirect("/admin/news", "已删除")


@protected.get("/rules", response_class=HTMLResponse)
def rules(request: Request, code: str = "", db: Session = Depends(get_db)):
    games = db.scalars(select(LotteryGame).order_by(LotteryGame.code)).all()
    if not code and games:
        code = next((g.code for g in games if g.is_national), games[0].code)
    rule = db.get(PlayRule, code) if code else None
    return templates.TemplateResponse(
        "rules.html",
        {"request": request, "title": "玩法规则", "section": "rules", "games": games, "code": code, "rule": rule, "flash": request.query_params.get("flash")},
    )


@protected.post("/rules")
def rules_save(code: str = Form(...), title: str = Form(...), body: str = Form(""), db: Session = Depends(get_db)):
    db.merge(PlayRule(code=code, title=title, body=body))
    db.commit()
    return _flash_redirect(f"/admin/rules?code={quote(code)}", "规则已保存")


@protected.get("/modules", response_class=HTMLResponse)
def modules(request: Request, db: Session = Depends(get_db)):
    rows = db.scalars(select(AppModule).order_by(AppModule.sort_order, AppModule.id)).all()
    return templates.TemplateResponse(
        "modules.html",
        {"request": request, "title": "功能模块", "section": "modules", "modules": rows, "flash": request.query_params.get("flash")},
    )


@protected.post("/modules/add")
def modules_add(id: str = Form(...), title: str = Form(...), icon: str = Form("extension"), db: Session = Depends(get_db)):
    db.merge(AppModule(id=id, title=title, icon=icon, ready=False, enabled=True))
    db.commit()
    return _flash_redirect("/admin/modules", "已新增")


@protected.post("/modules/{mid}")
def modules_save(
    mid: str,
    title: str = Form(...),
    icon: str = Form("extension"),
    sort_order: int = Form(0),
    ready: str | None = Form(None),
    enabled: str | None = Form(None),
    db: Session = Depends(get_db),
):
    m = db.get(AppModule, mid)
    if m:
        m.title = title
        m.icon = icon
        m.sort_order = sort_order
        m.ready = ready is not None
        m.enabled = enabled is not None
        db.commit()
    return _flash_redirect("/admin/modules", "已保存")


@protected.post("/modules/{mid}/delete")
def modules_delete(mid: str, db: Session = Depends(get_db)):
    m = db.get(AppModule, mid)
    if m:
        db.delete(m)
        db.commit()
    return _flash_redirect("/admin/modules", "已删除")


@protected.get("/experts", response_class=HTMLResponse)
def experts(request: Request, db: Session = Depends(get_db)):
    rows = db.scalars(select(ExpertPost).order_by(ExpertPost.id.desc())).all()
    return templates.TemplateResponse(
        "experts.html",
        {"request": request, "title": "专家内容", "section": "experts", "experts": rows, "flash": request.query_params.get("flash")},
    )


@protected.post("/experts/add")
def experts_add(
    author: str = Form(...),
    title: str = Form(...),
    summary: str = Form(""),
    score: int = Form(85),
    game_code: str = Form(""),
    db: Session = Depends(get_db),
):
    db.add(ExpertPost(author=author, title=title, summary=summary, score=score, game_code=game_code or None))
    db.commit()
    return _flash_redirect("/admin/experts", "已新增")


@protected.post("/experts/{eid}/delete")
def experts_delete(eid: int, db: Session = Depends(get_db)):
    e = db.get(ExpertPost, eid)
    if e:
        db.delete(e)
        db.commit()
    return _flash_redirect("/admin/experts", "已删除")


@protected.get("/lives", response_class=HTMLResponse)
def lives(request: Request, db: Session = Depends(get_db)):
    rows = db.scalars(select(LiveSession).order_by(LiveSession.sort_order, LiveSession.id.desc())).all()
    return templates.TemplateResponse(
        "lives.html",
        {"request": request, "title": "选号直播", "section": "lives", "lives": rows, "flash": request.query_params.get("flash")},
    )


@protected.post("/lives/add")
def lives_add(
    title: str = Form(...),
    host: str = Form(""),
    status: str = Form("upcoming"),
    url: str = Form(""),
    game_code: str = Form(""),
    db: Session = Depends(get_db),
):
    st = (status or "upcoming").strip().lower()
    if st not in {"upcoming", "live", "ended"}:
        st = "upcoming"
    db.add(
        LiveSession(
            title=title,
            host=host,
            status=st,
            url=url.strip() or None,
            game_code=game_code.strip() or None,
        )
    )
    db.commit()
    return _flash_redirect("/admin/lives", "已新增")


@protected.post("/lives/{lid}")
def lives_save(
    lid: int,
    title: str = Form(...),
    host: str = Form(""),
    status: str = Form("upcoming"),
    url: str = Form(""),
    game_code: str = Form(""),
    published: str = Form("1"),
    db: Session = Depends(get_db),
):
    row = db.get(LiveSession, lid)
    if not row:
        return _flash_redirect("/admin/lives", "记录不存在")
    st = (status or "upcoming").strip().lower()
    if st not in {"upcoming", "live", "ended"}:
        st = "upcoming"
    row.title = title
    row.host = host
    row.status = st
    row.url = url.strip() or None
    row.game_code = game_code.strip() or None
    row.published = published == "1"
    db.commit()
    return _flash_redirect("/admin/lives", "已保存")


@protected.post("/lives/{lid}/delete")
def lives_delete(lid: int, db: Session = Depends(get_db)):
    row = db.get(LiveSession, lid)
    if row:
        db.delete(row)
        db.commit()
    return _flash_redirect("/admin/lives", "已删除")


@protected.get("/scrape", response_class=HTMLResponse)
def scrape_page(request: Request, db: Session = Depends(get_db)):
    jobs = db.scalars(select(ScrapeJob).order_by(ScrapeJob.id.desc()).limit(30)).all()
    return templates.TemplateResponse(
        "scrape.html",
        {
            "request": request,
            "title": "爬取 / 定时",
            "section": "scrape",
            "scrape": _scrape_settings(db),
            "jobs": jobs,
            "crawl_script": str(settings.crawl_script),
            "scrape_root": str(settings.scrape_root),
            "flash": request.query_params.get("flash"),
        },
    )


@protected.post("/scrape/settings")
def scrape_settings_save(
    enabled: str = Form("1"),
    interval_seconds: int = Form(1),
    full_crawl_hours: int = Form(24),
    sync_scope: str = Form("all"),
    sync_codes: str = Form(""),
    db: Session = Depends(get_db),
):
    ss = _scrape_settings(db)
    ss.enabled = enabled == "1"
    # Floor at 1s for near-real-time lottery updates.
    ss.interval_seconds = max(1, min(int(interval_seconds), 3600))
    ss.interval_minutes = max(1, (ss.interval_seconds + 59) // 60)
    ss.full_crawl_hours = max(0, full_crawl_hours)
    scope = (sync_scope or "all").strip().lower()
    if scope not in {"all", "national", "custom"}:
        scope = "all"
    ss.sync_scope = scope
    cleaned = ",".join(c.strip() for c in sync_codes.replace(";", ",").split(",") if c.strip())
    ss.sync_codes = cleaned or None
    db.commit()
    reschedule_from_db()
    return _flash_redirect("/admin/scrape", "定时已更新")


@protected.post("/scrape/run/latest")
def scrape_run_latest(db: Session = Depends(get_db)):
    try:
        result = asyncio.run(sync_latest_from_api(db))
        return _flash_redirect("/admin/scrape", result.get("message", "ok"))
    except Exception as exc:
        return _flash_redirect("/admin/scrape", f"失败: {exc}")


@protected.post("/scrape/run/ingest")
def scrape_run_ingest(db: Session = Depends(get_db)):
    try:
        result = run_ingest_only(db)
        return _flash_redirect("/admin/scrape", result.get("message", "ok"))
    except Exception as exc:
        return _flash_redirect("/admin/scrape", f"失败: {exc}")


@protected.post("/scrape/run/full")
def scrape_run_full(db: Session = Depends(get_db)):
    try:
        result = run_full_crawl(db)
        return _flash_redirect("/admin/scrape", result.get("message", "ok"))
    except Exception as exc:
        return _flash_redirect("/admin/scrape", f"失败: {exc}")


@protected.post("/scrape/seed")
def scrape_seed(db: Session = Depends(get_db)):
    try:
        stats = ingest_from_fixtures(db)
        return _flash_redirect("/admin/", f"fixtures 初始化完成 · {stats}")
    except Exception as exc:
        return _flash_redirect("/admin/scrape", f"失败: {exc}")

router.include_router(protected)

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from .models import AppModule, Draw, ExpertPost, LiveSession, LotteryGame, LotteryGroup, NewsItem, PrizeTier


def catalog_payload(db: Session) -> dict:
    groups = db.scalars(select(LotteryGroup).order_by(LotteryGroup.sort_order, LotteryGroup.id)).all()
    games = db.scalars(
        select(LotteryGame).where(LotteryGame.enabled.is_(True)).order_by(LotteryGame.sort_order, LotteryGame.code)
    ).all()
    featured = [g.code for g in games if g.is_featured][:12]
    return {
        "source": "cn_lottery_backend",
        "groups": [
            {
                "id": g.id,
                "name": g.name,
                "games": [
                    {"code": x.code, "name": x.short_name or x.name, "type": x.type}
                    for x in games
                    if x.group_id == g.id
                ],
            }
            for g in groups
        ],
        "games": [
            {
                "code": g.code,
                "name": g.name,
                "type": g.type,
                "groupId": g.group_id,
                "groupName": next((x.name for x in groups if x.id == g.group_id), ""),
                "icon": g.icon,
                "region": g.region,
            }
            for g in games
        ],
        "homeFeaturedCodes": featured,
        "game_count": len(games),
    }


def latest_payload(db: Session) -> dict:
    draws = db.scalars(
        select(Draw)
        .where(Draw.is_latest.is_(True))
        .options(joinedload(Draw.game))
        .order_by(Draw.code)
    ).unique().all()
    items = []
    for d in draws:
        game = d.game
        if game is None or not game.enabled:
            continue
        items.append(
            {
                "code": d.code,
                "name": game.short_name or game.name,
                "type": game.type,
                "groupId": game.group_id,
                "groupName": game.group.name if game.group else "",
                "icon": game.icon,
                "series": d.series,
                "numbers": d.numbers,
                "nextSeries": d.next_series,
                "nextDate": d.next_date,
                "region": game.region,
                "winTime": d.win_time,
                "date": d.date_int,
                "firstPrizeCount": d.first_prize_count,
                "prizePool": d.prize_pool,
                "sales": d.sales,
                "prizes": [
                    {
                        "name": p.name,
                        "condition": p.condition,
                        "winners": p.winners,
                        "amount": p.amount,
                    }
                    for p in (d.prizes or [])
                ],
            }
        )
    return {"source": "cn_lottery_backend", "items": items}


def history_payload(db: Session, code: str, limit: int = 60) -> dict:
    rows = db.scalars(
        select(Draw)
        .where(Draw.code == code)
        .order_by(Draw.date_int.desc().nullslast(), Draw.id.desc())
        .limit(limit)
    ).all()
    return {
        "source": "cn_lottery_backend",
        "code": code,
        "items": [
            {
                "series": r.series,
                "numbers": r.numbers,
                "winTime": r.win_time,
                "date": r.date_int,
            }
            for r in rows
        ],
    }


def extras_payload(db: Session) -> dict:
    news = db.scalars(
        select(NewsItem)
        .where(NewsItem.published.is_(True))
        .order_by(NewsItem.sort_order, NewsItem.id)
        .limit(30)
    ).all()
    experts = db.scalars(
        select(ExpertPost)
        .where(ExpertPost.published.is_(True))
        .order_by(ExpertPost.score.desc(), ExpertPost.id.desc())
        .limit(40)
    ).all()
    modules = db.scalars(
        select(AppModule)
        .where(AppModule.enabled.is_(True))
        .order_by(AppModule.sort_order, AppModule.id)
    ).all()
    lives = db.scalars(
        select(LiveSession)
        .where(LiveSession.published.is_(True))
        .order_by(LiveSession.sort_order, LiveSession.id.desc())
        .limit(30)
    ).all()
    return {
        "source": "cn_lottery_backend",
        "news": [{"id": n.id, "title": n.title} for n in news],
        "experts": [
            {
                "id": e.id,
                "author": e.author,
                "title": e.title,
                "summary": e.summary,
                "score": e.score,
                "gameCode": e.game_code,
            }
            for e in experts
        ],
        "modules": [
            {
                "id": m.id,
                "title": m.title,
                "icon": m.icon,
                "ready": m.ready,
            }
            for m in modules
        ],
        "lives": [
            {
                "id": L.id,
                "title": L.title,
                "host": L.host,
                "status": L.status,
                "url": L.url,
                "gameCode": L.game_code,
            }
            for L in lives
        ],
    }

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .models import AppModule, ExpertPost, LiveSession, ScrapeSettings


DEFAULT_MODULES = [
    ("rules", "玩法规则", "menu_book", True, 1),
    ("boot", "开机号", "pin", True, 2),
    ("master", "大师方案", "workspace_premium", True, 3),
    ("share", "幸运晒票", "photo_library", False, 4),
    ("expert", "专家推荐", "military_tech", True, 5),
    ("topic", "专家专题", "auto_stories", True, 6),
    ("live", "选号直播", "live_tv", True, 7),
    ("replay", "出球回放", "videocam", True, 8),
]


def ensure_defaults(db: Session) -> None:
    ss = db.get(ScrapeSettings, 1)
    if ss is None:
        db.add(
            ScrapeSettings(
                id=1,
                enabled=settings.scrape_enabled,
                interval_minutes=max(1, settings.scrape_interval_seconds // 60),
                interval_seconds=settings.scrape_interval_seconds,
                full_crawl_hours=settings.full_crawl_interval_hours,
                sync_scope="all",
                sync_codes=settings.sync_codes or None,
            )
        )

    for mid, title, icon, ready, order in DEFAULT_MODULES:
        if db.get(AppModule, mid) is None:
            db.add(AppModule(id=mid, title=title, icon=icon, ready=ready, enabled=True, sort_order=order))

    if (db.scalar(select(func.count()).select_from(ExpertPost)) or 0) == 0:
        db.add_all(
            [
                ExpertPost(author="红蓝分析师", title="双色球关注冷号回补", summary="样例内容", score=92, game_code="FCSSQ"),
                ExpertPost(author="和大乐透", title="前区跨度偏大", summary="样例内容", score=88, game_code="CJDLT"),
                ExpertPost(author="3D定位组", title="福彩3D组和形态参考", summary="样例内容", score=85, game_code="FC3D"),
                ExpertPost(author="快乐8速递", title="快乐8区段均衡选号", summary="样例内容", score=80, game_code="FCKL8"),
            ]
        )

    live_mod = db.get(AppModule, "live")
    if live_mod is not None and not live_mod.ready:
        live_mod.ready = True

    if (db.scalar(select(func.count()).select_from(LiveSession)) or 0) == 0:
        db.add_all(
            [
                LiveSession(
                    title="双色球晚间选号室",
                    host="红蓝分析师",
                    status="live",
                    game_code="FCSSQ",
                    url=None,
                    sort_order=1,
                ),
                LiveSession(
                    title="大乐透开奖解读",
                    host="和大乐透",
                    status="upcoming",
                    game_code="CJDLT",
                    url=None,
                    sort_order=2,
                ),
                LiveSession(
                    title="3D午间复盘",
                    host="3D定位组",
                    status="ended",
                    game_code="FC3D",
                    url=None,
                    sort_order=3,
                ),
            ]
        )
    db.commit()

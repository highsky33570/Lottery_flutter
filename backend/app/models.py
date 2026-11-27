from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _now() -> datetime:
    return datetime.utcnow()


class LotteryGroup(Base):
    __tablename__ = "lottery_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    games: Mapped[list["LotteryGame"]] = relationship(back_populates="group", cascade="all, delete-orphan")


class LotteryGame(Base):
    __tablename__ = "lottery_games"

    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    short_name: Mapped[str | None] = mapped_column(String(64))
    type: Mapped[str | None] = mapped_column(String(32))
    icon: Mapped[str | None] = mapped_column(String(512))
    region: Mapped[str | None] = mapped_column(String(64))
    group_id: Mapped[int] = mapped_column(ForeignKey("lottery_groups.id"), index=True)
    schedule_hint: Mapped[str | None] = mapped_column(String(120))
    is_national: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    group: Mapped[LotteryGroup] = relationship(back_populates="games")
    draws: Mapped[list["Draw"]] = relationship(back_populates="game", cascade="all, delete-orphan")
    rule: Mapped["PlayRule | None"] = relationship(back_populates="game", uselist=False, cascade="all, delete-orphan")


class Draw(Base):
    __tablename__ = "draws"
    __table_args__ = (UniqueConstraint("code", "series", name="uq_draw_code_series"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(ForeignKey("lottery_games.code"), index=True)
    series: Mapped[str] = mapped_column(String(64), nullable=False)
    numbers: Mapped[str] = mapped_column(String(512), nullable=False)
    win_time: Mapped[str | None] = mapped_column(String(64))
    date_int: Mapped[int | None] = mapped_column(Integer)
    next_series: Mapped[str | None] = mapped_column(String(64))
    next_date: Mapped[str | None] = mapped_column(String(64))
    first_prize_count: Mapped[str | None] = mapped_column(String(64))
    prize_pool: Mapped[str | None] = mapped_column(String(64))
    sales: Mapped[str | None] = mapped_column(String(64))
    is_latest: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    game: Mapped[LotteryGame] = relationship(back_populates="draws")
    prizes: Mapped[list["PrizeTier"]] = relationship(back_populates="draw", cascade="all, delete-orphan")


class PrizeTier(Base):
    __tablename__ = "prize_tiers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    draw_id: Mapped[int] = mapped_column(ForeignKey("draws.id"), index=True)
    name: Mapped[str] = mapped_column(String(64))
    condition: Mapped[str] = mapped_column(String(120), default="")
    winners: Mapped[str] = mapped_column(String(64), default="-")
    amount: Mapped[str] = mapped_column(String(64), default="-")

    draw: Mapped[Draw] = relationship(back_populates="prizes")


class NewsItem(Base):
    __tablename__ = "news_items"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)


class PlayRule(Base):
    __tablename__ = "play_rules"

    code: Mapped[str] = mapped_column(ForeignKey("lottery_games.code"), primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text, default="")

    game: Mapped[LotteryGame] = relationship(back_populates="rule")


class AppModule(Base):
    __tablename__ = "app_modules"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(64))
    icon: Mapped[str] = mapped_column(String(64), default="extension")
    ready: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class ExpertPost(Base):
    __tablename__ = "expert_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    author: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(160))
    summary: Mapped[str] = mapped_column(String(256), default="")
    score: Mapped[int] = mapped_column(Integer, default=80)
    game_code: Mapped[str | None] = mapped_column(String(64))
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)


class LiveSession(Base):
    __tablename__ = "live_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(160))
    host: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(32), default="upcoming")  # upcoming|live|ended
    url: Mapped[str | None] = mapped_column(String(512))
    game_code: Mapped[str | None] = mapped_column(String(64))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)


class ScrapeSettings(Base):
    __tablename__ = "scrape_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False, default=1)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # Legacy field (minutes). Prefer interval_seconds for near-real-time sync.
    interval_minutes: Mapped[int] = mapped_column(Integer, default=10)
    # Latest sync cadence in seconds (HF lottery draws need sub-minute pulls).
    interval_seconds: Mapped[int] = mapped_column(Integer, default=15)
    full_crawl_hours: Mapped[int] = mapped_column(Integer, default=24)
    # latest sync scope: all | national | custom
    sync_scope: Mapped[str] = mapped_column(String(32), default="all")
    # comma-separated codes when sync_scope=custom (also used as optional allow-list overlay)
    sync_codes: Mapped[str | None] = mapped_column(String(512))
    last_latest_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_full_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_ingest_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_status: Mapped[str | None] = mapped_column(String(256))
    last_error: Mapped[str | None] = mapped_column(Text)


class ScrapeJob(Base):
    __tablename__ = "scrape_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(32))  # latest | full | ingest
    status: Mapped[str] = mapped_column(String(32), default="queued")
    message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

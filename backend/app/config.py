from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from .paths import bundled_fixtures_dir, install_dir


def _repo_root() -> Path:
    """CN_lottery repo root (parent of backend/) in source checkouts."""
    return Path(__file__).resolve().parents[2]


_REPO = _repo_root()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CNLOTTERY_", env_file=".env", extra="ignore")

    app_name: str = "一起开奖 · 后台"
    host: str = "0.0.0.0"
    port: int = 8787
    database_url: str = "sqlite:///./data/cn_lottery.db"

    scrape_root: Path = _REPO / "Scrapping" / "278250"
    crawl_script: Path = _REPO / "Crawl4AI" / "crawl_278250.py"
    fixtures_dir: Path = _REPO / "app" / "assets" / "data"
    python_exe: str = "python"

    # Near-real-time latest sync (seconds). Lottery needs ~1s freshness.
    scrape_interval_seconds: int = 1
    # Legacy minutes fallback when interval_seconds is unset in older DBs/env.
    scrape_interval_minutes: int = 10
    scrape_enabled: bool = True
    # Full Crawl4AI job interval (hours). 0 = manual only.
    full_crawl_interval_hours: int = 24

    history_keep: int = 200
    admin_username: str = "admin"
    admin_password: str = "admin123"
    # Session cookie signing for HTML admin login (set in production).
    session_secret: str = ""
    # Optional default allow-list for latest sync (comma-separated). Empty = use admin UI scope.
    sync_codes: str = ""


def _load_settings() -> Settings:
    root = install_dir()
    env_file = root / ".env"
    if env_file.exists():
        return Settings(_env_file=str(env_file))
    return Settings()


settings = _load_settings()
DATA_DIR = install_dir() / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
if settings.database_url.startswith("sqlite:///./"):
    db_path = DATA_DIR / "cn_lottery.db"
    settings.database_url = f"sqlite:///{db_path.as_posix()}"

# Prefer bundled fixtures when the configured path is missing (production binary).
if not settings.fixtures_dir.exists():
    bundled = bundled_fixtures_dir()
    if bundled.exists():
        settings.fixtures_dir = bundled

# Default Linux scrape dir next to the binary when Windows path is absent.
if not settings.scrape_root.exists():
    settings.scrape_root = install_dir() / "scrape"
settings.scrape_root.mkdir(parents=True, exist_ok=True)

# Stable-enough session secret for cookie signing when not explicitly set.
if not (settings.session_secret or "").strip():
    settings.session_secret = f"cnlottery-session::{settings.admin_username}::{settings.admin_password}"

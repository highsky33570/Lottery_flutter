from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .admin import router as admin_router
from .api_public import router as public_router
from .auth import AdminLoginRequired, is_logged_in, login_redirect_url
from .config import settings
from .db import SessionLocal, init_db
from .ingest import ingest_from_fixtures, ingest_from_scrape
from .paths import static_dir
from .scheduler import start_scheduler
from .seed import ensure_defaults

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie="cnlottery_admin",
    same_site="lax",
    https_only=False,
    max_age=60 * 60 * 24 * 7,
)
app.include_router(public_router)
app.include_router(admin_router)
app.mount("/static", StaticFiles(directory=str(static_dir())), name="static")


@app.exception_handler(AdminLoginRequired)
async def admin_login_required_handler(_request: Request, exc: AdminLoginRequired):
    return RedirectResponse(login_redirect_url(exc.next_url), status_code=303)


@app.on_event("startup")
def on_startup() -> None:
    if settings.admin_password in {"admin123", "change-me-now", "password", "admin"}:
        print(
            "[security] Admin password is a demo default. "
            "Set CNLOTTERY_ADMIN_PASSWORD in backend/.env before exposing /admin."
        )
    init_db()
    db = SessionLocal()
    try:
        ensure_defaults(db)
        # Bootstrap data if empty
        from sqlalchemy import func, select

        from .models import LotteryGame

        count = db.scalar(select(func.count()).select_from(LotteryGame)) or 0
        if count == 0:
            try:
                if settings.scrape_root.joinpath("games.json").exists():
                    ingest_from_scrape(db)
                else:
                    ingest_from_fixtures(db)
            except Exception as exc:
                print(f"[startup] seed skipped: {exc}")
    finally:
        db.close()
    start_scheduler()


@app.get("/")
def root(request: Request):
    """Admin entry: logged-in → /admin/, else → login page."""
    if is_logged_in(request):
        return RedirectResponse("/admin/", status_code=303)
    return RedirectResponse("/admin/login", status_code=303)


def run() -> None:
    import uvicorn

    # Pass app object so PyInstaller frozen builds do not need module path import.
    uvicorn.run(app, host=settings.host, port=settings.port, reload=False)


if __name__ == "__main__":
    run()

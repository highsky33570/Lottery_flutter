from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .db import get_db
from .services import catalog_payload, extras_payload, history_payload, latest_payload

router = APIRouter(prefix="/api")


@router.get("/health")
def health(db: Session = Depends(get_db)):
    return {"ok": True, "source": "cn_lottery_backend"}


@router.get("/catalog")
def catalog(db: Session = Depends(get_db)):
    return catalog_payload(db)


@router.get("/draws/latest")
def latest(db: Session = Depends(get_db)):
    return latest_payload(db)


@router.get("/draws/{code}/history")
def history(code: str, limit: int = Query(60, ge=1, le=200), db: Session = Depends(get_db)):
    return history_payload(db, code, limit)


@router.get("/home/extras")
def extras(db: Session = Depends(get_db)):
    return extras_payload(db)

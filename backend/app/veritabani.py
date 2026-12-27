"""Veritabanı bağlantısı. Her istek kendi oturumunu (Session) alır, iş bitince kapatılır."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.yapilandirma import yapilandirma


class Taban(DeclarativeBase):
    pass


def surucu_adresi(adres: str) -> str:
    """Neon ve benzerlerinin verdiği postgres:// adresini psycopg sürücüsüyle kullanır."""
    for on in ("postgres://", "postgresql://"):
        if adres.startswith(on):
            return "postgresql+psycopg://" + adres[len(on):]
    return adres


motor = create_engine(surucu_adresi(yapilandirma().database_url), pool_pre_ping=True)
OturumYap = sessionmaker(bind=motor, expire_on_commit=False)


def db_oturumu() -> Iterator[Session]:
    oturum = OturumYap()
    try:
        yield oturum
    finally:
        oturum.close()

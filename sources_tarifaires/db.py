"""Moteur SQLite et fabrique de sessions pour sources_tarifaires."""
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from . import config
from .models import Base

_engine = None
_engine_path = None
_SessionLocal = None


def get_engine(db_path: str | None = None):
    """Moteur SQLite (créé à la volée ; le chemin peut être surchargé, utile en test)."""
    global _engine, _engine_path, _SessionLocal
    path = db_path or os.getenv('RITA_SOURCES_DB_PATH', config.SOURCES_DB_PATH)
    # Comparer sur le chemin, pas sur str(url) (SQLAlchemy réencode ':memory:')
    if _engine is None or _engine_path != path:
        if path == ':memory:':
            # StaticPool : une seule connexion partagée, sinon chaque connexion
            # :memory: aurait sa propre base vide.
            from sqlalchemy.pool import StaticPool
            _engine = create_engine(
                'sqlite://', future=True,
                connect_args={'check_same_thread': False}, poolclass=StaticPool,
            )
        else:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            _engine = create_engine(f'sqlite:///{path}', future=True)
        _engine_path = path
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    return _engine


def get_session(db_path: str | None = None):
    """Ouvre une session sur la base des sources tarifaires."""
    get_engine(db_path)
    return _SessionLocal()


def init_db(db_path: str | None = None) -> None:
    """Crée les tables si elles n'existent pas."""
    Base.metadata.create_all(get_engine(db_path))


def reset_engine() -> None:
    """Oublie le moteur (tests : changement de base entre deux cas)."""
    global _engine, _engine_path, _SessionLocal
    _engine = None
    _engine_path = None
    _SessionLocal = None

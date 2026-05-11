from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings


_session_factory: Any | None = None


def get_session_factory() -> Any:
    global _session_factory
    if _session_factory is not None:
        return _session_factory

    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "SQLAlchemy is required to read PostgreSQL candles. "
            "Install project dependencies from dependencies.txt."
        ) from exc

    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        echo=False,
    )
    _session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )
    return _session_factory


@contextmanager
def get_session() -> Iterator[Any]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings
from StockBot.Modules.Analysis.decision_engine.chart_analiser.db_connection import get_session


@dataclass(frozen=True)
class Candle:
    ticker: str
    timeframe: str
    candle_time: datetime
    open: float
    high: float
    low: float
    close: float
    adjusted_close: float | None
    volume: float | None


def _as_float(value: Decimal | int | float | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _row_to_candle(row: object) -> Candle:
    return Candle(
        ticker=str(row.ticker).upper(),
        timeframe=str(row.timeframe),
        candle_time=row.candle_time,
        open=float(row.open),
        high=float(row.high),
        low=float(row.low),
        close=float(row.close),
        adjusted_close=_as_float(row.adjusted_close),
        volume=_as_float(row.volume),
    )


def _execute(session: Any, query: str, params: dict[str, object]) -> list[object]:
    try:
        from sqlalchemy import text
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "SQLAlchemy is required to read PostgreSQL candles. "
            "Install project dependencies from dependencies.txt."
        ) from exc

    return session.execute(text(query), params).fetchall()


def load_candles(
    session: Any,
    ticker: str,
    candle_timeframe: str = settings.DEFAULT_CANDLE_TIMEFRAME,
    limit: int | None = None,
) -> list[Candle]:
    query = """
        SELECT
            s.ticker,
            pc.timeframe,
            pc.candle_time,
            pc.open,
            pc.high,
            pc.low,
            pc.close,
            pc.adjusted_close,
            pc.volume
        FROM price_candles pc
        JOIN stocks s ON s.id = pc.stock_id
        WHERE s.ticker = :ticker
          AND pc.timeframe = :timeframe
        ORDER BY pc.candle_time DESC
    """
    params: dict[str, object] = {
        "ticker": ticker.upper(),
        "timeframe": candle_timeframe,
    }

    if limit is not None:
        query += "\nLIMIT :limit"
        params["limit"] = int(limit)

    rows = _execute(session, query, params)
    return [_row_to_candle(row) for row in reversed(rows)]


def load_all_candle_series(
    session: Any,
    candle_timeframe: str = settings.DEFAULT_CANDLE_TIMEFRAME,
    min_candles: int = settings.FEATURE_WINDOW + 2,
) -> dict[str, list[Candle]]:
    rows = _execute(
        session,
        """
            SELECT
                s.ticker,
                pc.timeframe,
                pc.candle_time,
                pc.open,
                pc.high,
                pc.low,
                pc.close,
                pc.adjusted_close,
                pc.volume
            FROM price_candles pc
            JOIN stocks s ON s.id = pc.stock_id
            WHERE pc.timeframe = :timeframe
            ORDER BY s.ticker ASC, pc.candle_time ASC
        """,
        {"timeframe": candle_timeframe},
    )

    grouped: dict[str, list[Candle]] = {}
    for row in rows:
        candle = _row_to_candle(row)
        grouped.setdefault(candle.ticker, []).append(candle)

    return {
        ticker: candles
        for ticker, candles in grouped.items()
        if len(candles) >= min_candles
    }


def load_latest_candles(
    ticker: str,
    candle_timeframe: str = settings.DEFAULT_CANDLE_TIMEFRAME,
    limit: int = settings.FEATURE_WINDOW,
) -> list[Candle]:
    with get_session() as session:
        return load_candles(
            session=session,
            ticker=ticker,
            candle_timeframe=candle_timeframe,
            limit=limit,
        )

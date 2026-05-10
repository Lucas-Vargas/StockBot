from datetime import datetime, timezone, timedelta
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from StockBot.Modules.data_pipeline.normalizers.candle_normalizer import NormalizedCandle


def get_or_create_stock(
    session: Session,
    ticker: str,
    name: str | None = None,
    exchange: str | None = None,
    currency: str | None = None,
) -> int:
    ticker = ticker.upper()

    result = session.execute(
        text("SELECT id FROM stocks WHERE ticker = :ticker"),
        {"ticker": ticker},
    ).fetchone()

    if result:
        return int(result.id)

    result = session.execute(
        text(
            """
            INSERT INTO stocks (ticker, name, exchange, currency)
            VALUES (:ticker, :name, :exchange, :currency)
            RETURNING id
            """
        ),
        {
            "ticker": ticker,
            "name": name,
            "exchange": exchange,
            "currency": currency,
        },
    ).fetchone()

    return int(result.id)


def get_or_create_data_source(
    session: Session,
    name: str,
    base_url: str | None = None,
) -> int:
    result = session.execute(
        text("SELECT id FROM data_sources WHERE name = :name"),
        {"name": name},
    ).fetchone()

    if result:
        return int(result.id)

    result = session.execute(
        text(
            """
            INSERT INTO data_sources (name, base_url)
            VALUES (:name, :base_url)
            RETURNING id
            """
        ),
        {
            "name": name,
            "base_url": base_url,
        },
    ).fetchone()

    return int(result.id)

def create_collection_run(
    session: Session,
    source_id: int | None,
    collector_name: str,
    metadata_json: dict | None = None,
) -> int:
    result = session.execute(
        text(
            """
            INSERT INTO collection_runs (
                source_id,
                collector_name,
                status,
                metadata_json
            )
            VALUES (
                :source_id,
                :collector_name,
                'running',
                CAST(:metadata_json AS JSONB)
            )
            RETURNING id
            """
        ),
        {
            "source_id": source_id,
            "collector_name": collector_name,
            "metadata_json": json.dumps(metadata_json) if metadata_json is not None else None,
        },
    ).fetchone()

    return int(result.id)

def finish_collection_run_success(
    session: Session,
    run_id: int,
    metadata_json: dict | None = None,
) -> None:
    session.execute(
        text(
            """
            UPDATE collection_runs
            SET
                status = 'success',
                finished_at = NOW(),
                metadata_json = CAST(:metadata_json AS JSONB)
            WHERE id = :run_id
            """
        ),
        {
            "run_id": run_id,
            "metadata_json": json.dumps(metadata_json) if metadata_json is not None else None,
        },
    )

def finish_collection_run_failed(
    session: Session,
    run_id: int,
    error_message: str,
    metadata_json: dict | None = None,
) -> None:
    session.execute(
        text(
            """
            UPDATE collection_runs
            SET
                status = 'failed',
                finished_at = NOW(),
                error_message = :error_message,
                metadata_json = CAST(:metadata_json AS JSONB)
            WHERE id = :run_id
            """
        ),
        {
            "run_id": run_id,
            "error_message": error_message,
            "metadata_json": json.dumps(metadata_json) if metadata_json is not None else None,
        },
    )

def upsert_price_candles(
    session: Session,
    stock_id: int,
    source_id: int,
    candles: list[NormalizedCandle],
) -> int:
    if not candles:
        return 0

    now = datetime.now(timezone.utc)
    
    print(f"Timeframe: {candles[0].timeframe}")
    match candles[0].timeframe:
        case '1d':
            now = now - timedelta(days=2)
            print(now)
        case '1w':
            now = now - timedelta(weeks=1, days=2)
        case '1mo':
            now = now - timedelta(days=32)
            
    print(f"Now: {now}")
    for candle in candles:   
        candle_date = candle.candle_time.date() 
        now_date = now.date()
        #print(f"Candle_date: {candle_date}, now_date: {now_date}")
        if True:
            
            session.execute(
               text(
                   """
                   INSERT INTO price_candles (
                       stock_id,
                       source_id,
                       timeframe,
                        candle_time,
                        open,
                        high,
                       low,
                        close,
                        adjusted_close,
                       volume,
                       raw_payload,
                       updated_at
                   )
                   VALUES (
                       :stock_id,
                      :source_id,
                       :timeframe,
                       :candle_time,
                       :open,
                       :high,
                       :low,
                       :close,
                       :adjusted_close,
                       :volume,
                       CAST(:raw_payload AS JSONB),
                       :updated_at
                   )
                   ON CONFLICT ON CONSTRAINT uq_price_candle_identity
                   DO UPDATE SET
                      open = EXCLUDED.open,
                      high = EXCLUDED.high,
                      low = EXCLUDED.low,
                      close = EXCLUDED.close,
                      adjusted_close = EXCLUDED.adjusted_close,
                     volume = EXCLUDED.volume,
                     raw_payload = EXCLUDED.raw_payload,
                     updated_at = EXCLUDED.updated_at
                 """
                ),
                {
                   "stock_id": stock_id,
                   "source_id": source_id,
                   "timeframe": candle.timeframe,
                   "candle_time": candle.candle_time,
                   "open": candle.open,
                   "high": candle.high,
                   "low": candle.low,
                   "close": candle.close,
                   "adjusted_close": candle.adjusted_close,
                   "volume": candle.volume,
                   "raw_payload": json.dumps(candle.raw_payload) if candle.raw_payload is not None else None,
                  "updated_at": now,
             },
            )
            print(f"Candle registered. Candle Time: {candle.candle_time}")
        #else:
            #print(f"Candle too old. Candle Time: {candle.candle_time}")
    return len(candles)
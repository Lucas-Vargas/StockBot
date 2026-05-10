from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class NormalizedCandle:
    ticker: str
    timeframe: str
    candle_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    adjusted_close: Decimal | None
    volume: Decimal | None
    raw_payload: dict[str, Any] | None = None


def timestamp_to_utc_datetime(timestamp: int | float) -> datetime:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def to_decimal(value: Any) -> Decimal:
    if value is None:
        raise ValueError("Cannot convert None to Decimal")

    return Decimal(str(value))


def normalize_candle_dict(
    ticker: str,
    timeframe: str,
    raw: dict[str, Any],
) -> NormalizedCandle:
    time_value = raw.get("time") or raw.get("timestamp") or raw.get("date")

    if time_value is None:
        raise ValueError("Candle has no time, timestamp, or date field.")

    if isinstance(time_value, datetime):
        candle_time = time_value.astimezone(timezone.utc)
    elif isinstance(time_value, str):
        candle_time = datetime.fromisoformat(
            time_value.replace("Z", "+00:00")
        ).astimezone(timezone.utc)
    elif isinstance(time_value, str):
        parsed_time = datetime.fromisoformat(
            time_value.replace("Z", "+00:00")
        )

        if parsed_time.tzinfo is None:
            candle_time = parsed_time.replace(tzinfo=timezone.utc)
        else:
            candle_time = parsed_time.astimezone(timezone.utc)
            
    else:
        candle_time = timestamp_to_utc_datetime(time_value)

    return NormalizedCandle(
        ticker=ticker.upper(),
        timeframe=timeframe,
        candle_time=candle_time,
        open=to_decimal(raw["open"]),
        high=to_decimal(raw["high"]),
        low=to_decimal(raw["low"]),
        close=to_decimal(raw["close"]),
        adjusted_close=to_decimal(raw["adjusted_close"])
        if raw.get("adjusted_close") is not None
        else None,
        volume=to_decimal(raw["volume"]) if raw.get("volume") is not None else None,
        raw_payload=raw,
    )
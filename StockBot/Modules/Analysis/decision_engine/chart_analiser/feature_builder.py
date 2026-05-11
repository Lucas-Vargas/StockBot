from math import log
import re

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings
from StockBot.Modules.Analysis.decision_engine.chart_analiser.data_loader import Candle


TIME_UNITS_IN_DAYS = {
    "m": 1 / (24 * 60),
    "h": 1 / 24,
    "d": 1,
    "w": 7,
    "mo": 30,
    "y": 365,
}


def parse_duration_to_days(value: str) -> float:
    match = re.fullmatch(r"\s*(\d+)\s*(mo|[mhdwy])\s*", value.lower())
    if not match:
        raise ValueError(
            f"Invalid duration '{value}'. Use values like '1d', '5d', '2w', or '1mo'."
        )

    amount = int(match.group(1))
    unit = match.group(2)
    return amount * TIME_UNITS_IN_DAYS[unit]


def horizon_to_periods(
    time_horizon: str,
    candle_timeframe: str = settings.DEFAULT_CANDLE_TIMEFRAME,
) -> int:
    horizon_days = parse_duration_to_days(time_horizon)
    candle_days = parse_duration_to_days(candle_timeframe)
    return max(1, round(horizon_days / candle_days))


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    if abs(denominator) < 1e-12:
        return default
    return numerator / denominator


def pct_change(current: float, previous: float) -> float:
    return safe_divide(current - previous, previous)


def simple_moving_average(values: list[float], window: int) -> float:
    if not values:
        return 0.0
    window_values = values[-window:]
    return sum(window_values) / len(window_values)


def calculate_rsi(closes: list[float], period: int = 14) -> float:
    if len(closes) < 2:
        return 50.0

    deltas = [closes[index] - closes[index - 1] for index in range(1, len(closes))]
    recent = deltas[-period:]
    gains = [value for value in recent if value > 0]
    losses = [-value for value in recent if value < 0]

    average_gain = sum(gains) / period
    average_loss = sum(losses) / period

    if average_loss == 0:
        return 100.0 if average_gain > 0 else 50.0

    relative_strength = average_gain / average_loss
    return 100.0 - (100.0 / (1.0 + relative_strength))


def build_feature_vector(
    candles: list[Candle],
    time_horizon: str = settings.DEFAULT_TIME_HORIZON,
    window: int = settings.FEATURE_WINDOW,
) -> list[float]:
    if len(candles) < window:
        raise ValueError(f"Need at least {window} candles, got {len(candles)}.")

    window_candles = candles[-window:]
    closes = [candle.close for candle in window_candles]
    volumes = [candle.volume or 0.0 for candle in window_candles]
    last_close = closes[-1]
    average_volume = sum(volumes) / len(volumes) if any(volumes) else 1.0

    features: list[float] = []
    for index, candle in enumerate(window_candles):
        previous_close = closes[index - 1] if index > 0 else candle.open
        candle_range = safe_divide(candle.high - candle.low, last_close)

        features.extend(
            [
                safe_divide(candle.open, last_close) - 1.0,
                safe_divide(candle.high, last_close) - 1.0,
                safe_divide(candle.low, last_close) - 1.0,
                safe_divide(candle.close, last_close) - 1.0,
                pct_change(candle.close, previous_close),
                candle_range,
                log(1.0 + safe_divide(candle.volume or 0.0, average_volume)),
            ]
        )

    returns = [pct_change(closes[index], closes[index - 1]) for index in range(1, len(closes))]
    volatility = (sum(value * value for value in returns[-20:]) / max(1, len(returns[-20:]))) ** 0.5
    sma_5 = simple_moving_average(closes, 5)
    sma_20 = simple_moving_average(closes, 20)
    sma_50 = simple_moving_average(closes, 50)
    high_20 = max(candle.high for candle in window_candles[-20:])
    low_20 = min(candle.low for candle in window_candles[-20:])
    rsi = calculate_rsi(closes)
    horizon_days = parse_duration_to_days(time_horizon)
    candle_days = parse_duration_to_days(window_candles[-1].timeframe)

    features.extend(
        [
            pct_change(closes[-1], closes[-2]) if len(closes) >= 2 else 0.0,
            pct_change(closes[-1], closes[-6]) if len(closes) >= 6 else 0.0,
            pct_change(closes[-1], closes[-21]) if len(closes) >= 21 else 0.0,
            safe_divide(last_close, sma_5) - 1.0,
            safe_divide(last_close, sma_20) - 1.0,
            safe_divide(last_close, sma_50) - 1.0,
            safe_divide(last_close - low_20, high_20 - low_20, 0.5),
            (rsi - 50.0) / 50.0,
            volatility,
            min(1.0, horizon_days / 365.0),
            min(1.0, horizon_days / max(candle_days, 1e-12) / 252.0),
        ]
    )

    return features


def future_return(
    candles: list[Candle],
    current_index: int,
    horizon_periods: int,
) -> float:
    current_close = candles[current_index].close
    future_index = current_index + horizon_periods
    future_close = candles[future_index].close
    return pct_change(future_close, current_close)


def technical_state(probability_up: float) -> str:
    if probability_up >= 0.7:
        return "strongly_bullish"
    if probability_up >= 0.55:
        return "mildly_bullish"
    if probability_up <= 0.3:
        return "strongly_bearish"
    if probability_up <= 0.45:
        return "mildly_bearish"
    return "neutral"

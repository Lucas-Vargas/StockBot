from dataclasses import dataclass
import random

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings
from StockBot.Modules.Analysis.decision_engine.chart_analiser.data_loader import Candle
from StockBot.Modules.Analysis.decision_engine.chart_analiser.feature_builder import (
    build_feature_vector,
    future_return,
    horizon_to_periods,
)


@dataclass(frozen=True)
class ChartSample:
    ticker: str
    features: list[float]
    label: int
    future_return: float


def build_samples_for_series(
    ticker: str,
    candles: list[Candle],
    time_horizon: str = settings.DEFAULT_TIME_HORIZON,
    window: int = settings.FEATURE_WINDOW,
) -> list[ChartSample]:
    if not candles:
        return []

    horizon_periods = horizon_to_periods(time_horizon, candles[-1].timeframe)
    last_usable_index = len(candles) - horizon_periods - 1

    samples: list[ChartSample] = []
    for current_index in range(window - 1, last_usable_index + 1):
        feature_candles = candles[current_index - window + 1 : current_index + 1]
        return_value = future_return(candles, current_index, horizon_periods)
        samples.append(
            ChartSample(
                ticker=ticker,
                features=build_feature_vector(feature_candles, time_horizon, window),
                label = 1 if return_value > settings.TARGET_RETURN else 0,
                future_return=return_value,
            )
        )

    return samples


def build_training_samples(
    series_by_ticker: dict[str, list[Candle]],
    time_horizon: str = settings.DEFAULT_TIME_HORIZON,
    window: int = settings.FEATURE_WINDOW,
) -> list[ChartSample]:
    samples: list[ChartSample] = []
    for ticker, candles in series_by_ticker.items():
        samples.extend(build_samples_for_series(ticker, candles, time_horizon, window))
    return samples


def split_samples(
    samples: list[ChartSample],
    train_split: float = settings.TRAIN_SPLIT,
    seed: int = settings.RANDOM_SEED,
) -> tuple[list[ChartSample], list[ChartSample]]:
    shuffled = samples[:]
    random.Random(seed).shuffle(shuffled)
    split_index = int(len(shuffled) * train_split)
    return shuffled[:split_index], shuffled[split_index:]

import argparse
import json
from pathlib import Path

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings
from StockBot.Modules.Analysis.decision_engine.chart_analiser.data_loader import load_latest_candles
from StockBot.Modules.Analysis.decision_engine.chart_analiser.feature_builder import (
    build_feature_vector,
    technical_state,
)
from StockBot.Modules.Analysis.decision_engine.chart_analiser.model import SimpleChartNeuralNetwork


def confidence_from_probability(probability_up: float) -> float:
    confidence = 0.5 + abs(probability_up - 0.5) * 1.6
    return max(0.5, min(0.99, confidence))


def predict_chart_signal(
    ticker: str,
    time_horizon: str = settings.DEFAULT_TIME_HORIZON,
    candle_timeframe: str = settings.DEFAULT_CANDLE_TIMEFRAME,
    model_path: Path = settings.MODEL_PATH,
    window: int = settings.FEATURE_WINDOW,
) -> dict[str, object]:
    if not model_path.exists():
        raise FileNotFoundError(
            f"Model file not found at {model_path}. Train it first with train.py."
        )

    candles = load_latest_candles(
        ticker=ticker,
        candle_timeframe=candle_timeframe,
        limit=window,
    )
    if len(candles) < window:
        raise RuntimeError(
            f"Need at least {window} candles for {ticker.upper()} on {candle_timeframe}; "
            f"found {len(candles)}."
        )

    model = SimpleChartNeuralNetwork.load(model_path)
    features = build_feature_vector(candles, time_horizon, window)
    probability_up = model.predict_probability(features)

    return {
        "ticker": ticker.upper(),
        "time_horizon": time_horizon,
        "probability_up": round(probability_up, 4),
        "confidence": round(confidence_from_probability(probability_up), 4),
        "technical_state": technical_state(probability_up),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict a chart signal for one ticker.")
    parser.add_argument("ticker")
    parser.add_argument("--time-horizon", default=settings.DEFAULT_TIME_HORIZON)
    parser.add_argument("--candle-timeframe", default=settings.DEFAULT_CANDLE_TIMEFRAME)
    parser.add_argument("--model-path", type=Path, default=settings.MODEL_PATH)
    parser.add_argument("--window", type=int, default=settings.FEATURE_WINDOW)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = predict_chart_signal(
        ticker=args.ticker,
        time_horizon=args.time_horizon,
        candle_timeframe=args.candle_timeframe,
        model_path=args.model_path,
        window=args.window,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

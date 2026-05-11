import argparse
from pathlib import Path

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings
from StockBot.Modules.Analysis.decision_engine.chart_analiser.data_loader import load_all_candle_series
from StockBot.Modules.Analysis.decision_engine.chart_analiser.dataset import (
    build_training_samples,
    split_samples,
)
from StockBot.Modules.Analysis.decision_engine.chart_analiser.db_connection import get_session
from StockBot.Modules.Analysis.decision_engine.chart_analiser.feature_builder import horizon_to_periods
from StockBot.Modules.Analysis.decision_engine.chart_analiser.metrics import classification_metrics
from StockBot.Modules.Analysis.decision_engine.chart_analiser.model import SimpleChartNeuralNetwork


def train_model(
    candle_timeframe: str = settings.DEFAULT_CANDLE_TIMEFRAME,
    time_horizon: str = settings.DEFAULT_TIME_HORIZON,
    output_path: Path = settings.MODEL_PATH,
    window: int = settings.FEATURE_WINDOW,
    epochs: int = settings.EPOCHS,
    learning_rate: float = settings.LEARNING_RATE,
    batch_size: int = settings.BATCH_SIZE,
) -> dict[str, object]:
    horizon_periods = horizon_to_periods(time_horizon, candle_timeframe)
    with get_session() as session:
        series_by_ticker = load_all_candle_series(
            session=session,
            candle_timeframe=candle_timeframe,
            min_candles=window + horizon_periods + 1,
        )

    samples = build_training_samples(series_by_ticker, time_horizon, window)
    print("Training preparation:")
    print(f"- Tickers loaded: {len(series_by_ticker)}")
    print(f"- Total samples built: {len(samples)}")
    print(f"- Candle timeframe: {candle_timeframe}")
    print(f"- Time horizon: {time_horizon}")
    print(f"- Feature window: {window}")
    
    if not samples:
        raise RuntimeError(
            "No training samples were built. Check that price_candles has enough candles "
            f"for timeframe={candle_timeframe} and horizon={time_horizon}."
        )

    train_samples, validation_samples = split_samples(samples)
    print("Dataset split:")
    print(f"- Train samples: {len(train_samples)}")
    print(f"- Validation samples: {len(validation_samples)}")

    if not train_samples:
        raise RuntimeError("Not enough samples to train.")

    train_rows = [sample.features for sample in train_samples]
    train_labels = [sample.label for sample in train_samples]

    model = SimpleChartNeuralNetwork(input_size=len(train_rows[0]))
    print("Training started...")
    model.fit(
        train_rows,
        train_labels,
        epochs=epochs,
        learning_rate=learning_rate,
        batch_size=batch_size,
    )

    validation_rows = [sample.features for sample in validation_samples] or train_rows
    validation_labels = [sample.label for sample in validation_samples] or train_labels
    validation_probabilities = [
        model.predict_probability(row)
        for row in validation_rows
    ]
    metrics = classification_metrics(validation_labels, validation_probabilities)
    print("Validation metrics:")
    print(f"- Accuracy: {metrics.accuracy:.4f}")
    print(f"- Precision: {metrics.precision:.4f}")
    print(f"- Recall: {metrics.recall:.4f}")
    print(f"- F1 score: {metrics.f1_score:.4f}")

    metadata: dict[str, object] = {
        "candle_timeframe": candle_timeframe,
        "time_horizon": time_horizon,
        "window": window,
        "epochs": epochs,
        "learning_rate": learning_rate,
        "batch_size": batch_size,
        "tickers": sorted(series_by_ticker),
        "train_samples": len(train_samples),
        "validation_samples": len(validation_samples),
        "metrics": metrics.__dict__,
    }
    model.save(output_path, metadata=metadata)
    return metadata


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the chart analyser neural network.")
    parser.add_argument("--candle-timeframe", default=settings.DEFAULT_CANDLE_TIMEFRAME)
    parser.add_argument("--time-horizon", default=settings.DEFAULT_TIME_HORIZON)
    parser.add_argument("--output-path", type=Path, default=settings.MODEL_PATH)
    parser.add_argument("--window", type=int, default=settings.FEATURE_WINDOW)
    parser.add_argument("--epochs", type=int, default=settings.EPOCHS)
    parser.add_argument("--learning-rate", type=float, default=settings.LEARNING_RATE)
    parser.add_argument("--batch-size", type=int, default=settings.BATCH_SIZE)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    metadata = train_model(
        candle_timeframe=args.candle_timeframe,
        time_horizon=args.time_horizon,
        output_path=args.output_path,
        window=args.window,
        epochs=args.epochs,
        learning_rate=args.learning_rate,
        batch_size=args.batch_size,
    )
    print("Model saved.")
    print(metadata)


if __name__ == "__main__":
    main()

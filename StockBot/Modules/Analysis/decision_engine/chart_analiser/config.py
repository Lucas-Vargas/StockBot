from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parents[5]
ENV_FILE = PROJECT_ROOT / ".env"
PACKAGE_ROOT = Path(__file__).resolve().parent
SAVED_MODELS_DIR = PACKAGE_ROOT / "saved_models"
DEFAULT_MODEL_PATH = SAVED_MODELS_DIR / "chart_model.pt"


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def _env_int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


def _env_float(name: str, default: float) -> float:
    return float(os.getenv(name, str(default)))


_load_env_file(ENV_FILE)


class ChartAnalyserSettings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://stokbot:stokbot@localhost:5432/stokbot",
    )

    DEFAULT_CANDLE_TIMEFRAME: str = os.getenv("DEFAULT_CANDLE_TIMEFRAME", "1d")
    DEFAULT_TIME_HORIZON: str = os.getenv("DEFAULT_TIME_HORIZON", "5d")
    FEATURE_WINDOW: int = _env_int("FEATURE_WINDOW", 60)
    HIDDEN_SIZE: int = _env_int("HIDDEN_SIZE", 32)
    BATCH_SIZE: int = _env_int("BATCH_SIZE", 32)
    LEARNING_RATE: float = _env_float("LEARNING_RATE", 0.001)
    EPOCHS: int = _env_int("EPOCHS", 2000)
    TRAIN_SPLIT: float = _env_float("TRAIN_SPLIT", 0.8)
    RANDOM_SEED: int = _env_int("RANDOM_SEED", 42)
    MODEL_PATH: Path = Path(os.getenv("MODEL_PATH", str(DEFAULT_MODEL_PATH)))
    TARGET_RETURN: float = _env_float("TARGET_RETURN", 0.015)
    TRAINING_PATIENCE = _env_float("TRAINING_PATIENCE", 0.05)


settings = ChartAnalyserSettings()

from dataclasses import dataclass
from math import sqrt
from pathlib import Path
from typing import Any

from StockBot.Modules.Analysis.decision_engine.chart_analiser.config import settings


def _require_torch() -> tuple[Any, Any, Any]:
    try:
        import torch
        from torch import nn
        from torch.utils.data import DataLoader, TensorDataset
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "PyTorch is required for the chart analyser neural network. "
            "Install project dependencies from dependencies.txt."
        ) from exc

    return torch, nn, (DataLoader, TensorDataset)


def _build_network(input_size: int, hidden_size: int) -> Any:
    _, nn, _ = _require_torch()
    return nn.Sequential(
        nn.Linear(input_size, hidden_size),
        nn.ReLU(),
        nn.Linear(hidden_size, max(4, hidden_size // 2)),
        nn.ReLU(),
        nn.Linear(max(4, hidden_size // 2), 1),
    )


@dataclass
class StandardScaler:
    mean: list[float]
    std: list[float]

    @classmethod
    def fit(cls, rows: list[list[float]]) -> "StandardScaler":
        if not rows:
            raise ValueError("Cannot fit scaler without rows.")

        columns = len(rows[0])
        mean = [0.0] * columns
        for row in rows:
            for index, value in enumerate(row):
                mean[index] += value
        mean = [value / len(rows) for value in mean]

        variance = [0.0] * columns
        for row in rows:
            for index, value in enumerate(row):
                diff = value - mean[index]
                variance[index] += diff * diff

        std = [sqrt(value / len(rows)) or 1.0 for value in variance]
        return cls(mean=mean, std=std)

    def transform(self, row: list[float]) -> list[float]:
        return [
            (value - self.mean[index]) / self.std[index]
            for index, value in enumerate(row)
        ]

    def transform_rows(self, rows: list[list[float]]) -> list[list[float]]:
        return [self.transform(row) for row in rows]

    def to_dict(self) -> dict[str, list[float]]:
        return {"mean": self.mean, "std": self.std}

    @classmethod
    def from_dict(cls, payload: dict[str, list[float]]) -> "StandardScaler":
        return cls(mean=payload["mean"], std=payload["std"])


class SimpleChartNeuralNetwork:
    def __init__(
        self,
        input_size: int,
        hidden_size: int = settings.HIDDEN_SIZE,
        seed: int = settings.RANDOM_SEED,
    ) -> None:
        self.input_size = input_size
        self.hidden_size = hidden_size
        torch, _, _ = _require_torch()
        torch.manual_seed(seed)
        self.network = _build_network(input_size, hidden_size)
        self.scaler: StandardScaler | None = None

    def predict_probability(self, row: list[float]) -> float:
        if self.scaler is None:
            raise ValueError("Model scaler is not fitted.")

        torch, _, _ = _require_torch()
        scaled = torch.tensor([self.scaler.transform(row)], dtype=torch.float32)
        self.network.eval()
        with torch.no_grad():
            logits = self.network(scaled)
            probability = torch.sigmoid(logits).item()
        return float(probability)

    def fit(
        self,
        rows: list[list[float]],
        labels: list[int],
        epochs: int = settings.EPOCHS,
        learning_rate: float = settings.LEARNING_RATE,
        seed: int = settings.RANDOM_SEED,
        batch_size: int = settings.BATCH_SIZE,
    ) -> None:
        if not rows:
            raise ValueError("Cannot train model without rows.")
        if len(rows) != len(labels):
            raise ValueError("rows and labels must have the same length.")

        torch, nn, data_tools = _require_torch()
        DataLoader, TensorDataset = data_tools
        torch.manual_seed(seed)

        self.scaler = StandardScaler.fit(rows)
        scaled_rows = self.scaler.transform_rows(rows)

        features_tensor = torch.tensor(scaled_rows, dtype=torch.float32)
        labels_tensor = torch.tensor(labels, dtype=torch.float32).view(-1, 1)
        dataset = TensorDataset(features_tensor, labels_tensor)
        loader = DataLoader(
            dataset,
            batch_size=max(1, batch_size),
            shuffle=True,
            generator=torch.Generator().manual_seed(seed),
        )

        loss_function = nn.BCEWithLogitsLoss()
        optimizer = torch.optim.Adam(self.network.parameters(), lr=learning_rate)
        self.network.train()

        trainin_break = False
        for epoch in range(epochs):
            total_loss = 0.0
            batch_count = 0
            for batch_features, batch_labels in loader:
                optimizer.zero_grad()
                logits = self.network(batch_features)
                loss = loss_function(logits, batch_labels)
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
                batch_count += 1
                average_loss = total_loss / max(1, batch_count)
                print(
                    f"Epoch {epoch + 1}/{epochs} | "
                    f"Loss: {average_loss:.6f}"
                )
                
                if (average_loss) < settings.TRAINING_PATIENCE:
                    trainin_break = True
                    break
            if trainin_break:
                break
                

    def to_checkpoint(self, metadata: dict[str, object] | None = None) -> dict[str, object]:
        if self.scaler is None:
            raise ValueError("Cannot save a model before fitting the scaler.")
        return {
            "input_size": self.input_size,
            "hidden_size": self.hidden_size,
            "state_dict": self.network.state_dict(),
            "scaler": self.scaler.to_dict(),
            "metadata": metadata or {},
        }

    @classmethod
    def from_checkpoint(cls, payload: dict[str, object]) -> "SimpleChartNeuralNetwork":
        model = cls(
            input_size=int(payload["input_size"]),
            hidden_size=int(payload["hidden_size"]),
        )
        model.network.load_state_dict(payload["state_dict"])  # type: ignore[arg-type]
        model.scaler = StandardScaler.from_dict(payload["scaler"])  # type: ignore[arg-type]
        return model

    def save(self, path: Path, metadata: dict[str, object] | None = None) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch, _, _ = _require_torch()
        torch.save(self.to_checkpoint(metadata), path)

    @classmethod
    def load(cls, path: Path) -> "SimpleChartNeuralNetwork":
        torch, _, _ = _require_torch()
        payload = torch.load(path, map_location="cpu")
        return cls.from_checkpoint(payload)

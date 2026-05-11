__all__ = ["predict_chart_signal", "train_model"]


def __getattr__(name: str):
    if name == "predict_chart_signal":
        from StockBot.Modules.Analysis.decision_engine.chart_analiser.predict import predict_chart_signal

        return predict_chart_signal
    if name == "train_model":
        from StockBot.Modules.Analysis.decision_engine.chart_analiser.train import train_model

        return train_model
    raise AttributeError(name)

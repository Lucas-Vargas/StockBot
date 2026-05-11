# StokBot Project Context

## Project Name

StokBot

## Project Goal

StokBot is an AI-assisted stock market analysis system.

The goal is **not** to immediately create an automatic trading bot. The current goal is to build a reliable technical and data foundation that can:

1. Collect stock market chart/candle data.
2. Store normalized market data in PostgreSQL.
3. Build technical indicators/features from the collected candles.
4. Train a chart/technical analysis model.
5. Later combine chart signals with news/NLP signals.
6. Output probabilities, confidence levels, stock state, public perception, and risk summaries.
7. Display the final analysis in a dashboard.
8. Eventually support backtesting, paper trading, and risk-managed investment suggestions.

The system should be modular, clean, and maintainable.

---

# High-Level Architecture

The intended architecture is:

```txt
Data Pipeline
    ↓
Feature Layer
    ↓
Analysis Models
    ├── News/Event Analysis Model
    └── Chart/Technical Analysis Model
    ↓
Decision Engine
    ↓
Risk Manager
    ↓
Dashboard
    ↓
Backtesting / Paper Trading / Future Execution
-- =========================================================
-- DATABASE STRUCTURE
-- AI Stock Analyzer - Data Pipeline
-- Tables:
-- stocks
-- data_sources
-- price_candles
-- collection_runs
-- =========================================================

-- Optional: create database first
-- CREATE DATABASE stock_ai;

-- =========================================================
-- TABLE: stocks
-- Stores each stock/share/asset identity
-- =========================================================

CREATE TABLE IF NOT EXISTS stocks (
    id SERIAL PRIMARY KEY,

    ticker VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(255),
    exchange VARCHAR(64),
    currency VARCHAR(16),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_stocks_ticker
ON stocks (ticker);


-- =========================================================
-- TABLE: data_sources
-- Stores where the collected data came from
-- Example: TradingView, Yahoo Finance, Investing, Custom Platform
-- =========================================================

CREATE TABLE IF NOT EXISTS data_sources (
    id SERIAL PRIMARY KEY,

    name VARCHAR(120) NOT NULL UNIQUE,
    base_url TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_data_sources_name
ON data_sources (name);


-- =========================================================
-- TABLE: price_candles
-- Stores normalized OHLCV candle/chart data
-- =========================================================

CREATE TABLE IF NOT EXISTS price_candles (
    id BIGSERIAL PRIMARY KEY,

    stock_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,

    timeframe VARCHAR(16) NOT NULL,
    candle_time TIMESTAMPTZ NOT NULL,

    open NUMERIC(18, 6) NOT NULL,
    high NUMERIC(18, 6) NOT NULL,
    low NUMERIC(18, 6) NOT NULL,
    close NUMERIC(18, 6) NOT NULL,
    adjusted_close NUMERIC(18, 6),
    volume NUMERIC(24, 4),

    raw_payload JSONB,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_price_candles_stock
        FOREIGN KEY (stock_id)
        REFERENCES stocks(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_price_candles_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(id)
        ON DELETE CASCADE,

    CONSTRAINT uq_price_candle_identity
        UNIQUE (stock_id, source_id, timeframe, candle_time),

    CONSTRAINT chk_price_candle_values
        CHECK (
            high >= low
            AND high >= open
            AND high >= close
            AND low <= open
            AND low <= close
        )
);

CREATE INDEX IF NOT EXISTS idx_price_candles_stock_timeframe_time
ON price_candles (stock_id, timeframe, candle_time DESC);

CREATE INDEX IF NOT EXISTS idx_price_candles_source
ON price_candles (source_id);

CREATE INDEX IF NOT EXISTS idx_price_candles_candle_time
ON price_candles (candle_time DESC);

CREATE INDEX IF NOT EXISTS idx_price_candles_raw_payload
ON price_candles USING GIN (raw_payload);


-- =========================================================
-- TABLE: collection_runs
-- Stores collector execution logs
-- Useful for debugging scraper/API failures
-- =========================================================

CREATE TABLE IF NOT EXISTS collection_runs (
    id BIGSERIAL PRIMARY KEY,

    source_id INTEGER,
    collector_name VARCHAR(120) NOT NULL,
    status VARCHAR(32) NOT NULL,

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,

    metadata_json JSONB,
    error_message TEXT,

    CONSTRAINT fk_collection_runs_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(id)
        ON DELETE SET NULL,

    CONSTRAINT chk_collection_runs_status
        CHECK (status IN ('running', 'success', 'failed', 'partial'))
);

CREATE INDEX IF NOT EXISTS idx_collection_runs_status
ON collection_runs (status);

CREATE INDEX IF NOT EXISTS idx_collection_runs_collector_name
ON collection_runs (collector_name);

CREATE INDEX IF NOT EXISTS idx_collection_runs_started_at
ON collection_runs (started_at DESC);

CREATE INDEX IF NOT EXISTS idx_collection_runs_metadata_json
ON collection_runs USING GIN (metadata_json);


-- =========================================================
-- TRIGGER: auto update updated_at on price_candles
-- =========================================================

CREATE OR REPLACE FUNCTION update_price_candles_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_price_candles_updated_at ON price_candles;

CREATE TRIGGER trg_price_candles_updated_at
BEFORE UPDATE ON price_candles
FOR EACH ROW
EXECUTE FUNCTION update_price_candles_updated_at();
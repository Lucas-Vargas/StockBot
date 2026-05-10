import argparse
import asyncio

from StockBot.Modules.data_pipeline.collectors.chart_collector import (
    ChartCollector,
    extract_generic_candles,
)
from StockBot.Modules.data_pipeline.config import settings
from StockBot.Modules.data_pipeline.database import SessionLocal
from StockBot.Modules.data_pipeline.repositories.candles_repository import (
    create_collection_run,
    finish_collection_run_failed,
    finish_collection_run_success,
    get_or_create_data_source,
    get_or_create_stock,
    upsert_price_candles,
)


async def collect_and_store(ticker: str, timeframe: str) -> None:
    collector = ChartCollector(
        source_name="CustomStockPlatform",
        base_url=settings.CHART_PLATFORM_BASE_URL,
        response_url_pattern=r"chart|candles|ohlc|history|timeseries",
        extractor=extract_generic_candles,
    )

    with SessionLocal() as session:
        source_id = get_or_create_data_source(
            session=session,
            name=collector.source_name,
            base_url=collector.base_url,
        )

        run_id = create_collection_run(
            session=session,
            source_id=source_id,
            collector_name="chart_collector",
            metadata_json={
                "ticker": ticker.upper(),
                "timeframe": timeframe,
            },
        )

        session.commit()

        try:
            candles = await collector.collect(
                ticker=ticker,
                timeframe=timeframe,
            )

            stock_id = get_or_create_stock(
                session=session,
                ticker=ticker,
            )

            upserted_count = upsert_price_candles(
                session=session,
                stock_id=stock_id,
                source_id=source_id,
                candles=candles,
            )

            finish_collection_run_success(
                session=session,
                run_id=run_id,
                metadata_json={
                    "ticker": ticker.upper(),
                    "timeframe": timeframe,
                    "candles_collected": len(candles),
                    "candles_upserted": upserted_count,
                },
            )

            session.commit()

            print(f"Ticker: {ticker.upper()}")
            print(f"Timeframe: {timeframe}")
            print(f"Candles collected: {len(candles)}")
            print(f"Candles upserted: {upserted_count}")

        except Exception as exc:
            session.rollback()

            finish_collection_run_failed(
                session=session,
                run_id=run_id,
                error_message=str(exc),
                metadata_json={
                    "ticker": ticker.upper(),
                    "timeframe": timeframe,
                },
            )

            session.commit()

            raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Run chart collector.")
    parser.add_argument("ticker", help="Stock ticker. Example: AAPL")
    parser.add_argument(
        "--timeframe",
        default="1d",
        help="Candle timeframe. Example: 1m, 5m, 1h, 1d",
    )

    args = parser.parse_args()

    asyncio.run(
        collect_and_store(
            ticker=args.ticker,
            timeframe=args.timeframe,
        )
    )


if __name__ == "__main__":
    main()
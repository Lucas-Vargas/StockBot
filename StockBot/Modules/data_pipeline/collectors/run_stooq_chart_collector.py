import argparse

from StockBot.Modules.data_pipeline.collectors.stooq_chart_collector import (
    StooqChartCollector,
)
from StockBot.Modules.data_pipeline.database import SessionLocal
from StockBot.Modules.data_pipeline.repositories.candles_repository import (
    create_collection_run,
    finish_collection_run_failed,
    finish_collection_run_success,
    get_or_create_data_source,
    get_or_create_stock,
    upsert_price_candles,
)


def collect_and_store(ticker: str, timeframe: str) -> None:
    collector = StooqChartCollector()

    with SessionLocal() as session:
        source_id = get_or_create_data_source(
            session=session,
            name=collector.source_name,
            base_url=collector.base_url,
        )

        run_id = create_collection_run(
            session=session,
            source_id=source_id,
            collector_name="stooq_chart_collector",
            metadata_json={
                "ticker": ticker.upper(),
                "timeframe": timeframe
            },
        )

        session.commit()

        try:
            candles = collector.collect(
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
    parser = argparse.ArgumentParser(description="Run Stooq chart collector.")
    parser.add_argument("ticker", help="Stock ticker. Example: AAPL")
    parser.add_argument("--timeframe", default="1d", help="Use: 1d, 1w, 1mo")

    args = parser.parse_args()

    collect_and_store(
        ticker=args.ticker,
        timeframe=args.timeframe,
    )


if __name__ == "__main__":
    main()
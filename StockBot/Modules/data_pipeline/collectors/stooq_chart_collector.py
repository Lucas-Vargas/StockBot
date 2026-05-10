import csv
from io import StringIO
import os

import requests

from StockBot.Modules.data_pipeline.config import settings
from StockBot.Modules.data_pipeline.normalizers.candle_normalizer import (
    NormalizedCandle,
    normalize_candle_dict,
)


class StooqChartCollector:
    source_name = "Stooq"
    base_url = settings.STOOQ_PLATFORM_BASE_URL

    def collect(
        self,
        ticker: str,
        timeframe: str = "1d",
    ) -> list[NormalizedCandle]:
        ticker = ticker.upper()
        stooq_symbol = self._to_stooq_symbol(ticker)
        interval = self._to_stooq_interval(timeframe)
        api_key = self._get_api_key(ticker)

        url = f"{self.base_url}/q/d/l/?s={stooq_symbol}&i={interval}&apikey={api_key}"

        if api_key:
            url += f"&apikey={api_key}"

        response = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            },
        )

        response.raise_for_status()

        print("STOOQ URL:", url)
        print("STOOQ STATUS:", response.status_code)
        print("STOOQ RESPONSE PREVIEW:")
        print(response.text[:500])

        return self._extract_candles(
            csv_text=response.text,
            ticker=ticker,
            timeframe=timeframe,
        )

    def _extract_candles(
        self,
        csv_text: str,
        ticker: str,
        timeframe: str,
    ) -> list[NormalizedCandle]:
        reader = csv.DictReader(StringIO(csv_text))

        candles: list[NormalizedCandle] = []

        for row in reader:
            if not row.get("Date") or row["Date"].lower() == "no data":
                continue

            raw = {
                "date": row["Date"],
                "open": row["Open"],
                "high": row["High"],
                "low": row["Low"],
                "close": row["Close"],
                "adjusted_close": None,
                "volume": row.get("Volume"),
            }

            candles.append(
                normalize_candle_dict(
                    ticker=ticker,
                    timeframe=timeframe,
                    raw=raw,
                )
            )

        return candles

    def _to_stooq_symbol(self, ticker: str) -> str:
        ticker = ticker.lower().strip()

        if "." in ticker:
            return ticker

        return f"{ticker}.us"

    def _to_stooq_interval(self, timeframe: str) -> str:
        mapping = {
            "1d": "d",
            "1w": "w",
            "1mo": "m",
        }

        if timeframe not in mapping:
            raise ValueError(
                f"Unsupported Stooq timeframe: {timeframe}. "
                "Use one of: 1d, 1w, 1mo"
            )

        return mapping[timeframe]

    def _get_api_key(self, ticker: str) -> str | None:
        env_name = f"STOOQ_KEY_{ticker.upper()}"
        api_key = os.getenv(env_name)

        print("ENV NAME:", env_name)
        print("API KEY FOUND:", bool(api_key))

        return api_key
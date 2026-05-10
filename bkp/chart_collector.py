import asyncio
import re
from typing import Any, Callable

from playwright.async_api import async_playwright

from StockBot.Modules.data_pipeline.config import settings
from StockBot.Modules.data_pipeline.normalizers.candle_normalizer import (
    NormalizedCandle,
    normalize_candle_dict,
)

CandleExtractor = Callable[[dict[str, Any], str, str], list[NormalizedCandle]]


class ChartCollector:
    def __init__(
        self,
        source_name: str,
        base_url: str,
        response_url_pattern: str,
        extractor: CandleExtractor,
    ) -> None:
        self.source_name = source_name
        self.base_url = base_url.rstrip("/")
        self.response_url_pattern = response_url_pattern
        self.extractor = extractor

    def build_chart_url(self, ticker: str) -> str:
        """
        Platform-specific URL builder.

        Change this when you define the real stock platform.
        Example:
        https://example.com/chart/AAPL
        """
        ticker = ticker.upper()
        if ticker == "AAPL" and settings.STOOQ_AAPL_KEY:
            return (
                "https://stooq.com/q/d/l/"
                f"?s=aapl.us&i=d&apikey={settings.STOOQ_AAPL_KEY}"
            )
        path = settings.CHART_PLATFORM_PATH_TEMPLATE.format(
            ticker=ticker
        )
        
        return f"{self.base_url}{path}"
    async def collect(
        self,
        ticker: str,
        timeframe: str = "1d",
        wait_ms: int = 5000,
    ) -> list[NormalizedCandle]:
        ticker = ticker.upper()
        candles: list[NormalizedCandle] = []
        errors: list[str] = []

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=settings.COLLECTOR_HEADLESS,
            )

            context = await browser.new_context(
                viewport={"width": 1440, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
            )

            page = await context.new_page()

            async def handle_response(response) -> None:
                if not re.search(self.response_url_pattern, response.url, re.IGNORECASE):
                    return

                content_type = response.headers.get("content-type", "").lower()
                if "application/json" not in content_type and "text/json" not in content_type:
                    return
                
                try:
                    payload = await response.json()
                    extracted_candles = self.extractor(payload, ticker, timeframe)
                    if extracted_candles:
                        candles.extend(extracted_candles)
                        print(f"Captured {len(extracted_candles)} candles from: {response.url}")
                except Exception as exc:
                    errors.append(f"Failed to parse JSON response {response.url}: {exc}")
                    
            page.on(
                "response",
                lambda response: asyncio.create_task(handle_response(response)),
            )

            chart_url = self.build_chart_url(ticker)

            await page.goto(
                chart_url,
                wait_until="networkidle",
                timeout=60_000,
            )

            await page.wait_for_timeout(wait_ms)

            await context.close()
            await browser.close()

        if errors:
            for error in errors:
                print(error)

        return deduplicate_candles(candles)


def deduplicate_candles(candles: list[NormalizedCandle]) -> list[NormalizedCandle]:
    unique: dict[tuple[str, str], NormalizedCandle] = {}

    for candle in candles:
        key = (candle.timeframe, candle.candle_time.isoformat())
        unique[key] = candle

    return list(unique.values())


def extract_generic_candles(
    payload: dict[str, Any],
    ticker: str,
    timeframe: str,
) -> list[NormalizedCandle]:
    """
    Generic extractor.

    You will probably need to change this after inspecting the real
    stock platform's network response.

    Expected example payload:
    {
        "candles": [
            {
                "time": 1714521600,
                "open": 180.1,
                "high": 182.3,
                "low": 179.9,
                "close": 181.5,
                "volume": 1000000
            }
        ]
    }
    """

    raw_candles = payload.get("candles") or payload.get("data") or []

    normalized: list[NormalizedCandle] = []

    for raw in raw_candles:
        normalized.append(
            normalize_candle_dict(
                ticker=ticker,
                timeframe=timeframe,
                raw=raw,
            )
        )

    return normalized
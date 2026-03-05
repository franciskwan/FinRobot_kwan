from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import yfinance as yf


@dataclass(slots=True)
class MarketSnapshot:
    ticker: str
    market: str
    normalized_symbol: str
    as_of_date: str
    company_name: str
    currency: str
    last_close: float | None
    return_1m_pct: float | None
    return_3m_pct: float | None
    market_cap: int | None
    trailing_pe: float | None
    summary: str
    headlines: list[str]

    def as_prompt_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "market": self.market,
            "symbol": self.normalized_symbol,
            "as_of_date": self.as_of_date,
            "company_name": self.company_name,
            "currency": self.currency,
            "last_close": self.last_close,
            "return_1m_pct": self.return_1m_pct,
            "return_3m_pct": self.return_3m_pct,
            "market_cap": self.market_cap,
            "trailing_pe": self.trailing_pe,
            "summary": self.summary,
            "headlines": self.headlines,
        }


def normalize_ticker(ticker: str, market: str) -> str:
    ticker = ticker.strip().upper()
    market = market.strip().upper()
    if market == "US":
        return ticker
    if market == "HK":
        if ticker.endswith(".HK"):
            return ticker
        if ticker.isdigit():
            return f"{int(ticker):04d}.HK"
        return f"{ticker}.HK"
    return ticker


def _safe_percent_change(first: float, last: float) -> float | None:
    if first == 0:
        return None
    return round(((last - first) / first) * 100, 2)


class YahooFinanceDataSource:
    def fetch_snapshot(self, ticker: str, market: str) -> MarketSnapshot:
        symbol = normalize_ticker(ticker, market)
        yticker = yf.Ticker(symbol)
        history = yticker.history(period="6mo", interval="1d", auto_adjust=False)
        info = yticker.info or {}
        news = yticker.news or []

        last_close = None
        return_1m_pct = None
        return_3m_pct = None
        if not history.empty:
            closes = history["Close"].dropna()
            if len(closes) > 0:
                last_close = round(float(closes.iloc[-1]), 4)
            if len(closes) > 22:
                return_1m_pct = _safe_percent_change(float(closes.iloc[-22]), float(closes.iloc[-1]))
            if len(closes) > 66:
                return_3m_pct = _safe_percent_change(float(closes.iloc[-66]), float(closes.iloc[-1]))

        company_name = info.get("longName") or info.get("shortName") or symbol
        summary = (info.get("longBusinessSummary") or "").strip()
        summary = summary[:1200]
        headlines = []
        for item in news[:8]:
            title = item.get("title")
            if title:
                headlines.append(title.strip())

        return MarketSnapshot(
            ticker=ticker.upper(),
            market=market.upper(),
            normalized_symbol=symbol,
            as_of_date=date.today().isoformat(),
            company_name=company_name,
            currency=info.get("currency", "USD"),
            last_close=last_close,
            return_1m_pct=return_1m_pct,
            return_3m_pct=return_3m_pct,
            market_cap=info.get("marketCap"),
            trailing_pe=info.get("trailingPE"),
            summary=summary,
            headlines=headlines,
        )

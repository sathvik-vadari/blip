#!/usr/bin/env python3
"""Intraday stock charts on an iDotMatrix display."""
import json, urllib.parse, urllib.request

TICKERS = ["AAPL", "NVDA", "TSLA"]


def fetch(ticker):
    """Today's 5-minute closes and yesterday's close, from Yahoo's chart endpoint."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?range=1d&interval=5m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=15))["chart"]["result"][0]
    closes = [c for c in r["indicators"]["quote"][0]["close"] if c is not None]
    return closes, r["meta"]["chartPreviousClose"]


if __name__ == "__main__":
    for t in TICKERS:
        closes, prev = fetch(t)
        print(f"{t}  last {closes[-1]:.2f}  prev close {prev:.2f}")

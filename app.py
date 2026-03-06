from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

YAHOO_QUOTE_URL = "https://finance.yahoo.com/quote/{symbol}"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36"
)


def _get_quote_data(symbol: str) -> dict[str, Any]:
    url = YAHOO_QUOTE_URL.format(symbol=symbol)
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
    response.raise_for_status()

    match = re.search(r"root\.App\.main\s*=\s*(\{.*?\});", response.text, re.DOTALL)
    if not match:
        raise ValueError("找不到股票資料，請確認代號是否正確。")

    payload = json.loads(match.group(1))
    stores = payload["context"]["dispatcher"]["stores"]
    quote_store = stores.get("QuoteSummaryStore") or {}
    price_store = quote_store.get("price") or stores.get("StreamDataStore", {}).get("quoteData", {}).get(symbol, {})

    if not price_store:
        raise ValueError("目前無法取得該股票資料。")

    return {
        "symbol": price_store.get("symbol") or symbol,
        "name": (price_store.get("shortName") or price_store.get("longName") or symbol),
        "price": _safe_raw(price_store.get("regularMarketPrice")),
        "change": _safe_raw(price_store.get("regularMarketChange")),
        "change_percent": _safe_raw(price_store.get("regularMarketChangePercent")),
        "market_state": price_store.get("marketState") or "UNKNOWN",
        "currency": price_store.get("currency") or "",
        "time": _format_timestamp(_safe_raw(price_store.get("regularMarketTime"))),
    }


def _safe_raw(value: Any) -> Any:
    if isinstance(value, dict):
        return value.get("raw", value.get("fmt"))
    return value


def _format_timestamp(ts: Any) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


@app.route("/")
def home() -> str:
    return render_template("index.html")


@app.route("/api/stock")
def stock_api():
    symbol = request.args.get("symbol", "").strip().upper()
    if not symbol:
        return jsonify({"error": "請輸入股票代號"}), 400

    try:
        data = _get_quote_data(symbol)
        if data["price"] is None:
            return jsonify({"error": "查無即時價格"}), 404
        return jsonify(data)
    except requests.RequestException:
        return jsonify({"error": "連線失敗，請稍後再試"}), 502
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        return jsonify({"error": str(exc)}), 404


if __name__ == "__main__":
    app.run(debug=True)

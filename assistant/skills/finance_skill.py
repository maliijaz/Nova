import requests

GET_STOCK_PRICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_stock_price",
        "description": "Get the current stock price for a ticker symbol, e.g. 'AAPL', 'TSLA', 'MSFT'.",
        "parameters": {
            "type": "object",
            "properties": {"symbol": {"type": "string"}},
            "required": ["symbol"],
        },
    },
}

GET_CRYPTO_PRICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_crypto_price",
        "description": "Get the current price of a cryptocurrency, e.g. 'bitcoin', 'ethereum', 'dogecoin'.",
        "parameters": {
            "type": "object",
            "properties": {
                "coin": {"type": "string", "description": "Coin name, e.g. 'bitcoin' not 'BTC'."},
                "vs_currency": {"type": "string", "description": "Currency to price in, default 'usd'."},
            },
            "required": ["coin"],
        },
    },
}

_HEADERS = {"User-Agent": "Mozilla/5.0"}


def get_stock_price(symbol: str) -> str:
    symbol = symbol.strip().upper()
    try:
        r = requests.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
            headers=_HEADERS,
            timeout=10,
        ).json()
        meta = r["chart"]["result"][0]["meta"]
        price = meta["regularMarketPrice"]
        currency = meta.get("currency", "")
        change_pct = meta.get("regularMarketChangePercent")
        change_str = f" ({change_pct:+.2f}%)" if change_pct is not None else ""
        return f"{symbol}: {price} {currency}{change_str}"
    except Exception:
        return f"Couldn't find stock data for '{symbol}'."


def get_crypto_price(coin: str, vs_currency: str = "usd") -> str:
    coin = coin.strip().lower()
    vs_currency = (vs_currency or "usd").strip().lower()
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": coin, "vs_currencies": vs_currency},
            timeout=10,
        ).json()
        price = r[coin][vs_currency]
        return f"{coin.capitalize()}: {price} {vs_currency.upper()}"
    except Exception:
        return f"Couldn't find price data for '{coin}'."

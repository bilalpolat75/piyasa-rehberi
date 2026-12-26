import time
import yfinance as yf
import pandas as pd

BIST100_SAMPLE = [
    "THYAO", "ASELS", "GARAN", "AKBNK", "YKBNK",
    "ISCTR", "KCHOL", "SAHOL", "TUPRS", "EREGL",
    "BIMAS", "SASA", "SISE", "FROTO", "TOASO"
]

# Basit bellek içi önbellek (Cache)
_LIST_CACHE = {"data": [], "timestamp": 0}
_INFO_CACHE = {}
CACHE_TTL = 120  # 2 dakika


def get_quick_list(symbols=None, force_refresh: bool = False) -> list:
    """Tüm hisseleri TEK istekte (yf.download) hızlıca çeker ve önbelleğe alır."""
    global _LIST_CACHE
    now = time.time()

    if not force_refresh and _LIST_CACHE["data"] and (now - _LIST_CACHE["timestamp"] < CACHE_TTL):
        return _LIST_CACHE["data"]

    if symbols is None:
        symbols = BIST100_SAMPLE

    tickers = [f"{s.upper()}.IS" for s in symbols]
    results = []

    try:
        df = yf.download(tickers, period="5d", group_by="ticker", threads=True, progress=False)
        for sym, tk in zip(symbols, tickers):
            try:
                hist = df[tk] if len(tickers) > 1 else df
                hist = hist.dropna(subset=["Close"])
                if hist.empty:
                    continue
                current_price = float(hist["Close"].iloc[-1])
                prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else current_price
                change_pct = ((current_price - prev_close) / prev_close) * 100 if prev_close else 0
                volume = float(hist["Volume"].iloc[-1]) if "Volume" in hist and pd.notna(hist["Volume"].iloc[-1]) else 0

                results.append({
                    "symbol": sym.upper(),
                    "price": round(current_price, 2),
                    "change_pct": round(change_pct, 2),
                    "volume": volume
                })
            except Exception as inner_e:
                print(f"{sym} işlenemedi: {inner_e}")
    except Exception as e:
        print(f"Toplu veri çekme hatası: {e}")

    if results:
        _LIST_CACHE = {"data": results, "timestamp": now}
    return results


def get_stock_info(symbol: str, force_refresh: bool = False) -> dict:
    """Tek bir hissenin temel analiz ve fiyat verilerini önbellekli çeker."""
    sym = symbol.upper()
    now = time.time()
    if not force_refresh and sym in _INFO_CACHE and (now - _INFO_CACHE[sym]["timestamp"] < CACHE_TTL):
        return _INFO_CACHE[sym]["data"]

    ticker_symbol = f"{sym}.IS"
    try:
        stock = yf.Ticker(ticker_symbol)
        info = stock.info
        hist = stock.history(period="5d")

        if hist.empty:
            return {"error": f"{sym} için veri bulunamadı."}

        current_price = float(hist["Close"].iloc[-1])
        prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else current_price
        change_pct = ((current_price - prev_close) / prev_close) * 100 if prev_close else 0

        data = {
            "symbol": sym,
            "name": info.get("longName", sym),
            "price": round(current_price, 2),
            "change_pct": round(change_pct, 2),
            "volume": info.get("volume", "N/A"),
            "market_cap": info.get("marketCap", "N/A"),
            "pe_ratio": round(info.get("trailingPE", 0), 2) if info.get("trailingPE") else "N/A",
            "pb_ratio": round(info.get("priceToBook", 0), 2) if info.get("priceToBook") else "N/A",
            "book_value": round(info.get("bookValue", 0), 2) if info.get("bookValue") else "N/A",
            "high_52w": round(info.get("fiftyTwoWeekHigh", 0), 2) if info.get("fiftyTwoWeekHigh") else "N/A",
            "low_52w": round(info.get("fiftyTwoWeekLow", 0), 2) if info.get("fiftyTwoWeekLow") else "N/A",
        }
        _INFO_CACHE[sym] = {"data": data, "timestamp": now}
        return data
    except Exception as e:
        return {"error": str(e)}


def get_stock_history(symbol: str, interval: str = "1d") -> pd.DataFrame:
    """Seçilen mum aralığına göre mümkün olan en geniş geçmiş veriyi çeker."""
    ticker_symbol = f"{symbol.upper()}.IS"
    period_map = {
        "1m": "7d",
        "5m": "60d",
        "15m": "60d",
        "30m": "60d",
        "1h": "730d",
        "1d": "max",
    }
    period = period_map.get(interval, "3mo")
    try:
        df = yf.Ticker(ticker_symbol).history(period=period, interval=interval)
        return df
    except Exception as e:
        print(f"{symbol} ({interval}) geçmiş verisi çekilemedi: {e}")
        return pd.DataFrame()
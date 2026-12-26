import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import pandas as pd
import yfinance as yf

from bist_sectors import BIST_SECTORS, ALL_BIST_SYMBOLS

# Bellek içi önbellek (Cache)
_SECTOR_CACHE = {}

# Zaman dilimine göre yfinance için en uygun geçmiş periyot
INTERVAL_PERIOD_MAP = {
    "1m": "5d",
    "5m": "1mo",
    "15m": "1mo",
    "30m": "1mo",
    "1h": "6mo",
    "1d": "2y",
}


def get_stock_info(symbol: str) -> dict:
    """Seçilen hissenin güncel fiyat ve temel analiz verilerini çeker."""
    sym = symbol.strip().upper()
    ticker_str = f"{sym}.IS"
    try:
        tk = yf.Ticker(ticker_str)
        info = tk.info or {}

        hist = tk.history(period="5d", interval="1d")
        if hist.empty:
            return {"error": f"{sym} için veri bulunamadı."}

        hist = hist.dropna(subset=["Close"])
        last_close = float(hist["Close"].iloc[-1])
        prev_close = float(hist["Close"].iloc[-2]) if len(hist) >= 2 else last_close
        change_pct = ((last_close - prev_close) / prev_close * 100) if prev_close else 0.0
        volume = float(hist["Volume"].iloc[-1]) if "Volume" in hist else 0.0

        pe_ratio = info.get("trailingPE")
        pb_ratio = info.get("priceToBook")
        book_value = info.get("bookValue")
        market_cap = info.get("marketCap")
        high_52w = info.get("fiftyTwoWeekHigh")
        low_52w = info.get("fiftyTwoWeekLow")

        return {
            "symbol": sym,
            "name": info.get("shortName") or info.get("longName") or sym,
            "price": last_close,
            "change_pct": change_pct,
            "volume": volume,
            "pe_ratio": f"{pe_ratio:.2f}" if isinstance(pe_ratio, (int, float)) else "N/A",
            "pb_ratio": f"{pb_ratio:.2f}" if isinstance(pb_ratio, (int, float)) else "N/A",
            "book_value": f"{book_value:.2f}" if isinstance(book_value, (int, float)) else "N/A",
            "market_cap": market_cap if market_cap else "N/A",
            "high_52w": f"{high_52w:.2f}" if isinstance(high_52w, (int, float)) else "N/A",
            "low_52w": f"{low_52w:.2f}" if isinstance(low_52w, (int, float)) else "N/A",
        }
    except Exception as e:
        return {"error": f"{sym} verisi alınırken hata oluştu: {e}"}


def get_stock_history(symbol: str, interval: str = "1d") -> pd.DataFrame:
    """Seçilen hissenin OHLCV mum verilerini istenen zaman diliminde çeker."""
    sym = symbol.strip().upper()
    ticker_str = f"{sym}.IS"
    period = INTERVAL_PERIOD_MAP.get(interval, "1y")
    try:
        tk = yf.Ticker(ticker_str)
        df = tk.history(period=period, interval=interval)
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        return df
    except Exception as e:
        print(f"Grafik verisi hatası ({sym} - {interval}): {e}")
        return pd.DataFrame()


def _download_chunk(symbols: list) -> list:
    """Hisse listesini tek bir toplu yfinance isteğiyle indirir."""
    if not symbols:
        return []
    tickers = [f"{s}.IS" for s in symbols]
    results = []
    try:
        data = yf.download(
            tickers=tickers,
            period="5d",
            interval="1d",
            group_by="ticker",
            threads=True,
            progress=False,
        )
        for sym in symbols:
            tk = f"{sym}.IS"
            try:
                df = data[tk] if len(tickers) > 1 else data
                df = df.dropna(subset=["Close"])
                if df.empty:
                    continue
                last_close = float(df["Close"].iloc[-1])
                prev_close = float(df["Close"].iloc[-2]) if len(df) >= 2 else last_close
                change_pct = ((last_close - prev_close) / prev_close * 100) if prev_close else 0.0
                volume = float(df["Volume"].iloc[-1]) if "Volume" in df else 0.0
                results.append({
                    "symbol": sym,
                    "price": last_close,
                    "change_pct": change_pct,
                    "volume": volume,
                })
            except Exception:
                continue
    except Exception as e:
        print(f"Toplu veri hatası: {e}")
    return results


def get_sector_stocks(sector_name: str, force_refresh: bool = False) -> list:
    """Seçilen sektördeki veya tüm BIST'teki hisseleri parçalı çekip önbelleğe alır."""
    if not force_refresh and sector_name in _SECTOR_CACHE:
        return _SECTOR_CACHE[sector_name]

    symbols = ALL_BIST_SYMBOLS if sector_name == "Tümü" else BIST_SECTORS.get(sector_name, [])
    if not symbols:
        return []

    results = []
    chunk_size = 50
    for i in range(0, len(symbols), chunk_size):
        chunk = symbols[i:i + chunk_size]
        results.extend(_download_chunk(chunk))

    _SECTOR_CACHE[sector_name] = results
    return results


def get_stock_news(symbol: str = None, max_items: int = 12) -> list:
    """Hisseye özel veya genel BIST haberlerini Google News RSS üzerinden çeker."""
    query = f"{symbol.upper()} hisse borsa" if symbol else "BIST100 Borsa İstanbul"
    encoded_q = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded_q}&hl=tr&gl=TR&ceid=TR:tr"

    news_list = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:max_items]:
            title = item.findtext("title", default="Başlık yok")
            link = item.findtext("link", default="")
            pub_date = item.findtext("pubDate", default="")
            source_el = item.find("source")
            source = source_el.text if source_el is not None else "Haber"
            news_list.append({
                "title": title,
                "link": link,
                "source": source,
                "date": pub_date[:16] if pub_date else "",
            })
    except Exception as e:
        print(f"Haber çekme hatası: {e}")
    return news_list
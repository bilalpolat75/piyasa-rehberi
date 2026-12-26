import random
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Eğitim verisi: İleride buraya istediğin kadar yeni örnek cümle ve kategori ekleyebilirsin
TRAINING_DATA = {
    "selam": [
        "merhaba", "selam", "selamın aleyküm", "nasılsın", "naber",
        "günaydın", "iyi akşamlar", "hey", "kimsin", "ne yapabiliyorsun",
    ],
    "rsi": [
        "rsi nedir", "rsi ne durumda", "rsi kaç", "aşırı alım var mı",
        "aşırı satım mı", "hisse şişti mi", "momentum nasıl", "rsi yorumla",
        "alım bölgesinde mi", "satım bölgesinde mi",
    ],
    "destek_direnc": [
        "destek neresi", "direnç neresi", "nereden döner", "kritik seviyeler",
        "dip neresi", "tepe neresi", "bollinger bantları", "fiyat aralığı",
        "stop seviyesi", "destek direnç noktaları",
    ],
    "trend": [
        "trend ne yönde", "yön yukarı mı aşağı mı", "sma20 sma50",
        "hareketli ortalama", "yükseliş trendinde mi", "düşüş trendinde mi",
        "kısa vadeli yön", "grafik ne diyor", "trend analizi",
    ],
    "temel": [
        "f/k kaç", "pd/dd oranı", "ucuz mu pahalı mı", "çarpanlar nasıl",
        "temel analiz", "defter değeri", "hisse ucuz mu", "pahalı mı",
        "bilanço çarpanları",
    ],
    "haber": [
        "haberler neler", "son haber", "yeni gelişme var mı", "kap var mı",
        "gündem ne", "haber akışı nasıl", "son dakika",
    ],
    "tavsiye": [
        "alınır mı", "satılır mı", "ne yapmalıyım", "alım fırsatı mı",
        "satış zamanı mı", "yatırım tavsiyesi", "sen olsan alır mısın",
        "bu hisse gider mi", "tutar mı",
    ],
    "ozet": [
        "genel özet", "analiz et", "hisseyi yorumla", "durumu nasıl",
        "özetle", "ne düşünüyorsun", "değerlendir",
    ],
}


class LocalStockChatbot:
    def __init__(self):
        self.sentences = []
        self.labels = []
        for intent, phrases in TRAINING_DATA.items():
            for p in phrases:
                self.sentences.append(p.lower())
                self.labels.append(intent)

        # Karakter n-gram'ları Türkçe ekler (gidiyor/gider/gitmez, desteğe/destek) için çok iyi çalışır
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        self.tfidf_matrix = self.vectorizer.fit_transform(self.sentences)

    def predict_intent(self, text: str) -> tuple[str, float]:
        query_vec = self.vectorizer.transform([text.lower().strip()])
        sims = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        best_idx = int(sims.argmax())
        best_score = float(sims[best_idx])
        if best_score < 0.22:
            return "unknown", best_score
        return self.labels[best_idx], best_score

    def reply(self, question: str, ctx: dict) -> str:
        intent, score = self.predict_intent(question)
        if not ctx:
            return "Veriler henüz yükleniyor, birkaç saniye sonra tekrar sorabilirsin."

        sym = ctx.get("symbol", "Hisse")
        price = ctx.get("price", 0.0)
        rsi = ctx.get("rsi", 50.0)
        sma20 = ctx.get("sma20", price)
        sma50 = ctx.get("sma50", price)
        support = ctx.get("support", price)
        resistance = ctx.get("resistance", price)
        bb_low = ctx.get("bb_lower", price)
        bb_high = ctx.get("bb_upper", price)
        pe = ctx.get("pe", "N/A")
        pb = ctx.get("pb", "N/A")
        trend = ctx.get("trend", "Belirsiz")
        summary = ctx.get("summary", "")
        news_titles = ctx.get("news_titles", [])

        if intent == "selam":
            return random.choice([
                f"Selam! Şu an {sym} verilerini takip ediyorum. RSI, destek/direnç, trend, F/K veya haberler hakkında sorabilirsin.",
                f"Merhaba! {sym} ({price:.2f} TL) için teknik ve temel analiz özetine hazırım. Ne merak ediyorsun?",
            ])

        if intent == "rsi":
            if rsi >= 70:
                yorum = "Aşırı alım bölgesinde; kısa vadede kâr satışı veya düzeltme riski var."
            elif rsi <= 30:
                yorum = "Aşırı satım bölgesinde; tepki yükselişi potansiyeli oluşabilir."
            else:
                yorum = "Dengeli (nötr) bölgede, net bir aşırı şişme ya da çöküş sinyali yok."
            return f"{sym} RSI(14) değeri: {rsi:.1f}. {yorum}"

        if intent == "destek_direnc":
            return (
                f"{sym} için son 20 günlük yakın destek {support:.2f} TL, "
                f"yakın direnç {resistance:.2f} TL.\n"
                f"Bollinger alt bandı {bb_low:.2f} TL, üst bandı ise {bb_high:.2f} TL seviyesinde."
            )

        if intent == "trend":
            return (
                f"{sym} trend görünümü: {trend}.\n"
                f"Güncel fiyat {price:.2f} TL | SMA20: {sma20:.2f} TL | SMA50: {sma50:.2f} TL."
            )

        if intent == "temel":
            return (
                f"{sym} temel çarpanları → F/K: {pe} | PD/DD: {pb}.\n"
                f"Sektör ortalamasıyla kıyaslayarak ucuzluk/pahalılık değerlendirmesi yapmak en sağlıklısıdır."
            )

        if intent == "haber":
            if not news_titles:
                return f"{sym} için güncel haber başlığı bulunamadı."
            top_news = "\n• ".join(news_titles[:3])
            return f"{sym} ile ilgili öne çıkan son haberler:\n• {top_news}"

        if intent == "tavsiye":
            return (
                f"Doğrudan al/sat tavsiyesi veremem ama {sym} için algoritmik özet şu:\n"
                f"{summary}\n"
                f"(RSI: {rsi:.1f} | Destek: {support:.2f} TL | Direnç: {resistance:.2f} TL)"
            )

        if intent == "ozet":
            return (
                f"{sym} ({price:.2f} TL) Genel Özet:\n"
                f"• Trend: {trend}\n"
                f"• RSI(14): {rsi:.1f}\n"
                f"• Destek / Direnç: {support:.2f} TL / {resistance:.2f} TL\n"
                f"• {summary}"
            )

        return (
            f"Sorunu tam anlayamadım (eşleşme skoru: {score:.2f}). "
            f"{sym} hakkında şunları sorabilirsin: 'RSI kaç?', 'Destek neresi?', "
            f"'Trend ne yönde?', 'F/K ucuz mu?', 'Haberler neler?' veya 'Genel özet'."
        )
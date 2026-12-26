# piyasa-rehberi
# 📈 PiyasaRehberi — BIST Finans & Analiz Terminali

**PiyasaRehberi**, Borsa İstanbul (BIST) hisselerini takip etmek, teknik analiz yapmak ve güncel haberlere ulaşmak için Python ile geliştirilmiş, koyu tema / altın vurgulu modern bir masaüstü terminalidir.

## ✨ Öne Çıkan Özellikler
- **Sektör Bazlı Hızlı Liste:** Bankacılık, Enerji, Savunma & Teknoloji, Havacılık, GYO dahil 10 farklı sektörde 200+ BIST hissesi.
- **Performans & Sayfalama:** Parçalı veri çekme (chunking), bellek içi önbellek (cache) ve sayfalama sayesinde donmadan çalışır.
- **En Çok Yükselen / Düşenler:** Tek tıkla sektör içi veya tüm BIST'te günlük performans sıralaması.
- **Gelişmiş Teknik Analiz Grafikleri:** `mplfinance` destekli Mum/Çizgi grafikleri, SMA20, SMA50, Bollinger Bantları, Hacim ve RSI göstergeleri.
- **Akıcı Çizim Araçları (Blitting):** Grafik üzerinde fare ile takılmadan trend çizgisi ve yatay destek/direnç çizme, zoom ve kaydırma (pan).
- **Canlı Haber Akışı:** Genel BIST veya seçili hisseye özel Google News RSS entegrasyonu.
- **Lokal AI Analiz Asistanı:** İnternet/API anahtarı gerektirmeyen, `scikit-learn` (TF-IDF) tabanlı Türkçe teknik & temel analiz chatbot'u.

## 🛠️ Kullanılan Teknolojiler
- **Arayüz:** `CustomTkinter`
- **Veri & Analiz:** `yfinance`, `pandas`, `scikit-learn`
- **Grafik:** `mplfinance`, `matplotlib`

## 🚀 Kurulum ve Çalıştırma
```bash
git clone [https://github.com/bilalpolat75/piyasa-rehberi.git](https://github.com/bilalpolat75/piyasa-rehberi.git)
cd piyasa-rehberi
pip install -r requirements.txt
python app.py

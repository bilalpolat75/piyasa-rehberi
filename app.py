import threading
import webbrowser
import customtkinter as ctk
import pandas as pd
import matplotlib.pyplot as plt
import mplfinance as mpf
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from data_fetcher import get_stock_info, get_stock_history, get_stock_news, get_sector_stocks
from bist_sectors import BIST_SECTORS
from local_chatbot import LocalStockChatbot

# Tema ayarları
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# Renk Paleti (Siyah - Asil Koyu Sarı / Altın - Kırmızı - Yeşil Mumlar)
BG_COLOR = "#0B0E11"
CARD_COLOR = "#161A1E"
ACCENT_COLOR = "#C89B3C"       # Asil koyu sarı / altın (UI vurguları için)
ACCENT_HOVER = "#A67C2B"       # Hover koyu altın
GREEN_COLOR = "#0ECB81"        # Sadece yükseliş mumları ve %+ değerler için
RED_COLOR = "#F6465D"
TEXT_COLOR = "#EAECEF"
SUBTEXT_COLOR = "#848E9C"
YELLOW_COLOR = "#D4AF37"       # Trend çizgisi ve SMA20


def format_large_number(value):
    if value == "N/A" or value is None:
        return "N/A"
    try:
        num = float(value)
        if num >= 1_000_000_000:
            return f"{num / 1_000_000_000:.2f} Mr"
        if num >= 1_000_000:
            return f"{num / 1_000_000:.2f} Mn"
        if num >= 1_000:
            return f"{num / 1_000:.1f} B"
        return f"{num:,.0f}"
    except Exception:
        return str(value)


def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, float("nan"))
    return 100 - (100 / (1 + rs))


class BorsaApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PiyasaRehberi")
        self.geometry("1360x840")
        self.configure(fg_color=BG_COLOR)

        self.current_symbol = "THYAO"
        self.current_info = None
        self.current_hist = None

        # Lokal Chatbot (TF-IDF tabanlı)
        self.chatbot = LocalStockChatbot()

        # Liste Durumu
        self.current_sector = "Tümü"
        self.current_sort = "normal"  # normal, gainers, losers
        self.current_page = 0
        self.page_size = 50
        self.cached_list_stocks = []

        # Grafik ve Çizim Ayarları
        self.chart_type = ctk.StringVar(value="Mum")
        self.chart_interval = ctk.StringVar(value="1d")
        self.draw_mode = ctk.StringVar(value="Gez")  # Gez, Trend, Yatay
        self.show_sma20 = ctk.BooleanVar(value=True)
        self.show_sma50 = ctk.BooleanVar(value=False)
        self.show_bb = ctk.BooleanVar(value=False)
        self.show_volume = ctk.BooleanVar(value=True)
        self.show_rsi = ctk.BooleanVar(value=True)

        self.drawn_lines = []
        self.drawn_hlines = []

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- ÜST BAR ---
        self.topbar = ctk.CTkFrame(self, fg_color=CARD_COLOR, height=60, corner_radius=0)
        self.topbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.topbar.grid_columnconfigure(1, weight=1)

        self.logo_label = ctk.CTkLabel(
            self.topbar, text="PiyasaRehberi",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=ACCENT_COLOR
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=15)

        self.search_frame = ctk.CTkFrame(self.topbar, fg_color="transparent")
        self.search_frame.grid(row=0, column=1, padx=20, pady=10, sticky="e")

        self.search_entry = ctk.CTkEntry(
            self.search_frame, placeholder_text="Hisse kodu ara (örn: THYAO)...",
            width=250, fg_color=BG_COLOR, border_color="#2B3139", text_color=TEXT_COLOR
        )
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<Return>", lambda event: self.search_stock())

        self.search_btn = ctk.CTkButton(
            self.search_frame, text="Ara", width=80,
            fg_color=ACCENT_COLOR, hover_color=ACCENT_HOVER, text_color="#000000",
            font=ctk.CTkFont(weight="bold"),
            command=self.search_stock
        )
        self.search_btn.pack(side="left")

        # --- SOL MENÜ ---
        self.sidebar = ctk.CTkFrame(self, fg_color=CARD_COLOR, width=200, corner_radius=0)
        self.sidebar.grid(row=1, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        self.btn_dashboard = self.create_nav_button("Hisseler", self.show_dashboard, 0)
        self.btn_detail = self.create_nav_button("Grafik & Detay", lambda: self.show_detail(self.current_symbol), 1)
        self.btn_news = self.create_nav_button("Haberler", self.show_news, 2)
        self.btn_ai = self.create_nav_button("AI Analiz", self.show_ai, 3)

        # --- SAĞ ANA İÇERİK ---
        self.main_content = ctk.CTkFrame(self, fg_color=BG_COLOR, corner_radius=0)
        self.main_content.grid(row=1, column=1, sticky="nsew", padx=20, pady=20)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(2, weight=1)

        self.show_dashboard()

    def create_nav_button(self, text, command, row):
        btn = ctk.CTkButton(
            self.sidebar, text=text, anchor="w", height=40,
            fg_color="transparent", text_color=TEXT_COLOR,
            hover_color="#2B3139", font=ctk.CTkFont(size=14),
            command=command
        )
        btn.grid(row=row, column=0, padx=15, pady=(15 if row == 0 else 5), sticky="ew")
        return btn

    def clear_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()

    def search_stock(self):
        symbol = self.search_entry.get().strip().upper()
        if not symbol:
            return
        self.current_symbol = symbol
        self.drawn_lines.clear()
        self.drawn_hlines.clear()
        self.show_detail(symbol)

    # --- 1. HİSSELER (TÜMÜ + SEKTÖRLER + EN ÇOK YÜKSELEN / DÜŞEN) ---
    def show_dashboard(self, sector_name=None, sort_mode=None, force_refresh=False):
        self.clear_content()
        if sector_name is not None:
            self.current_sector = sector_name
            self.current_page = 0
        if sort_mode is not None:
            self.current_sort = sort_mode
            self.current_page = 0

        sector_options = ["Tümü"] + list(BIST_SECTORS.keys())
        if self.current_sector not in sector_options:
            self.current_sector = "Tümü"

        header = ctk.CTkFrame(self.main_content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(
            header, text=f"Hisseler — {self.current_sector}",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXT_COLOR
        ).pack(side="left")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        sector_menu = ctk.CTkOptionMenu(
            controls,
            values=sector_options,
            width=210,
            fg_color=CARD_COLOR,
            button_color="#2B3139",
            button_hover_color=ACCENT_COLOR,
            dropdown_fg_color=CARD_COLOR,
            text_color=TEXT_COLOR,
            command=lambda chosen: self.show_dashboard(sector_name=chosen, force_refresh=False),
        )
        sector_menu.set(self.current_sector)
        sector_menu.pack(side="left", padx=(0, 10))

        refresh_btn = ctk.CTkButton(
            controls, text="Yenile", width=90,
            fg_color="#2B3139", hover_color=ACCENT_HOVER, text_color=TEXT_COLOR,
            command=lambda: self.show_dashboard(sector_name=self.current_sector, force_refresh=True)
        )
        refresh_btn.pack(side="left")

        filter_bar = ctk.CTkFrame(self.main_content, fg_color=CARD_COLOR, corner_radius=6)
        filter_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        def make_filter_btn(label, mode, active_color):
            is_active = self.current_sort == mode
            ctk.CTkButton(
                filter_bar,
                text=label,
                height=30,
                fg_color=active_color if is_active else "#2B3139",
                hover_color=active_color,
                text_color="#000000" if is_active else TEXT_COLOR,
                font=ctk.CTkFont(size=12, weight="bold"),
                command=lambda: self.apply_sort_and_render(list_frame, footer_frame, mode),
            ).pack(side="left", padx=8, pady=6)

        make_filter_btn("Tümü", "normal", ACCENT_COLOR)
        make_filter_btn("▲ En Çok Yükselenler", "gainers", GREEN_COLOR)
        make_filter_btn("▼ En Çok Düşenler", "losers", RED_COLOR)

        list_frame = ctk.CTkScrollableFrame(self.main_content, fg_color=CARD_COLOR, corner_radius=8)
        list_frame.grid(row=2, column=0, sticky="nsew")

        footer_frame = ctk.CTkFrame(self.main_content, fg_color="transparent")
        footer_frame.grid(row=3, column=0, sticky="ew", pady=(8, 0))

        loading_lbl = ctk.CTkLabel(
            list_frame, text=f"{self.current_sector} verileri yükleniyor, lütfen bekle...",
            text_color=SUBTEXT_COLOR, font=ctk.CTkFont(size=14)
        )
        loading_lbl.pack(pady=40)

        def fetch():
            stocks = get_sector_stocks(self.current_sector, force_refresh=force_refresh)
            self.cached_list_stocks = stocks
            self.after(0, lambda: self.render_dashboard_table(list_frame, footer_frame))

        threading.Thread(target=fetch, daemon=True).start()

    def apply_sort_and_render(self, list_frame, footer_frame, sort_mode):
        self.current_sort = sort_mode
        self.current_page = 0
        self.show_dashboard(sector_name=self.current_sector, sort_mode=sort_mode, force_refresh=False)

    def change_page(self, delta, list_frame, footer_frame):
        self.current_page += delta
        self.render_dashboard_table(list_frame, footer_frame)

    def render_dashboard_table(self, container, footer_frame):
        for w in container.winfo_children():
            w.destroy()
        for w in footer_frame.winfo_children():
            w.destroy()

        stocks = list(self.cached_list_stocks)
        if not stocks:
            ctk.CTkLabel(
                container, text="Veri çekilemedi. İnternet bağlantını kontrol et.",
                text_color=RED_COLOR, font=ctk.CTkFont(size=14, weight="bold")
            ).pack(pady=40)
            return

        if self.current_sort == "gainers":
            stocks.sort(key=lambda x: x["change_pct"], reverse=True)
        elif self.current_sort == "losers":
            stocks.sort(key=lambda x: x["change_pct"])

        total = len(stocks)
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.current_page = max(0, min(self.current_page, total_pages - 1))

        start_idx = self.current_page * self.page_size
        end_idx = start_idx + self.page_size
        page_items = stocks[start_idx:end_idx]

        header_row = ctk.CTkFrame(container, fg_color="#1E2329", corner_radius=6)
        header_row.pack(fill="x", padx=10, pady=(10, 6))
        for text, w, anchor in [
            ("Hisse", 120, "w"),
            ("Fiyat (TL)", 120, "e"),
            ("Değişim", 120, "e"),
            ("Hacim", 140, "e"),
            ("İşlem", 100, "center"),
        ]:
            ctk.CTkLabel(
                header_row, text=text, width=w, anchor=anchor,
                font=ctk.CTkFont(size=13, weight="bold"), text_color=SUBTEXT_COLOR
            ).pack(side="left", expand=True, fill="x", padx=10, pady=8)

        for s in page_items:
            is_up = s["change_pct"] >= 0
            color = GREEN_COLOR if is_up else RED_COLOR
            sign = "+" if is_up else ""

            row = ctk.CTkFrame(container, fg_color=BG_COLOR, corner_radius=6)
            row.pack(fill="x", padx=10, pady=3)

            ctk.CTkLabel(row, text=s["symbol"], width=120, anchor="w", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_COLOR).pack(side="left", expand=True, fill="x", padx=10, pady=8)
            ctk.CTkLabel(row, text=f"{s['price']:.2f}", width=120, anchor="e", font=ctk.CTkFont(size=14), text_color=TEXT_COLOR).pack(side="left", expand=True, fill="x", padx=10, pady=8)
            ctk.CTkLabel(row, text=f"{sign}%{s['change_pct']:.2f}", width=120, anchor="e", font=ctk.CTkFont(size=14, weight="bold"), text_color=color).pack(side="left", expand=True, fill="x", padx=10, pady=8)
            ctk.CTkLabel(row, text=format_large_number(s["volume"]), width=140, anchor="e", font=ctk.CTkFont(size=13), text_color=SUBTEXT_COLOR).pack(side="left", expand=True, fill="x", padx=10, pady=8)

            btn_wrap = ctk.CTkFrame(row, fg_color="transparent", width=100)
            btn_wrap.pack(side="left", expand=True, fill="x", padx=10, pady=5)
            sym = s["symbol"]
            ctk.CTkButton(
                btn_wrap, text="Detay", width=70, height=28,
                fg_color="#2B3139", hover_color=ACCENT_COLOR, text_color=TEXT_COLOR,
                command=lambda x=sym: self.show_detail(x)
            ).pack()

        ctk.CTkLabel(
            footer_frame,
            text=f"Toplam {total} hisse | Sayfa {self.current_page + 1} / {total_pages}",
            font=ctk.CTkFont(size=12), text_color=SUBTEXT_COLOR
        ).pack(side="left")

        if total_pages > 1:
            nav = ctk.CTkFrame(footer_frame, fg_color="transparent")
            nav.pack(side="right")

            prev_btn = ctk.CTkButton(
                nav, text="← Önceki", width=95, height=28,
                fg_color="#2B3139", hover_color=ACCENT_COLOR, text_color=TEXT_COLOR,
                state="normal" if self.current_page > 0 else "disabled",
                command=lambda: self.change_page(-1, container, footer_frame)
            )
            prev_btn.pack(side="left", padx=(0, 6))

            next_btn = ctk.CTkButton(
                nav, text="Sonraki →", width=95, height=28,
                fg_color="#2B3139", hover_color=ACCENT_COLOR, text_color=TEXT_COLOR,
                state="normal" if self.current_page < total_pages - 1 else "disabled",
                command=lambda: self.change_page(1, container, footer_frame)
            )
            next_btn.pack(side="left")

    # --- 2. GRAFİK & DETAY (MUMLU + TEKNİK ANALİZ + BLITTING ÇİZİM) ---
    def show_detail(self, symbol="THYAO", reload_interval=False):
        self.clear_content()
        if symbol.upper() != self.current_symbol:
            self.drawn_lines.clear()
            self.drawn_hlines.clear()
        self.current_symbol = symbol.upper()
        interval = self.chart_interval.get()

        loading = ctk.CTkLabel(
            self.main_content, text=f"{self.current_symbol} ({interval}) mum verileri yükleniyor...",
            font=ctk.CTkFont(size=16), text_color=SUBTEXT_COLOR
        )
        loading.grid(row=0, column=0, pady=40)

        def fetch():
            info = self.current_info if (reload_interval and self.current_info and self.current_info.get("symbol") == self.current_symbol) else get_stock_info(self.current_symbol)
            hist = get_stock_history(self.current_symbol, interval=interval)
            self.after(0, lambda: self.render_detail_view(info, hist))

        threading.Thread(target=fetch, daemon=True).start()

    def clear_drawings(self, chart_area):
        self.drawn_lines.clear()
        self.drawn_hlines.clear()
        self.draw_chart(chart_area)

    def render_detail_view(self, info, hist):
        self.clear_content()
        self.current_info = info
        self.current_hist = hist

        if "error" in info:
            ctk.CTkLabel(
                self.main_content, text=f"Hata: {info['error']}",
                font=ctk.CTkFont(size=16, weight="bold"), text_color=RED_COLOR
            ).grid(row=0, column=0, pady=40)
            return

        is_up = info["change_pct"] >= 0
        color = GREEN_COLOR if is_up else RED_COLOR
        sign = "+" if is_up else ""

        top_info = ctk.CTkFrame(self.main_content, fg_color=CARD_COLOR, corner_radius=8)
        top_info.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkLabel(
            top_info, text=f"{info['symbol']}  —  {info['name']}",
            font=ctk.CTkFont(size=18, weight="bold"), text_color=TEXT_COLOR
        ).pack(side="left", padx=20, pady=10)

        ctk.CTkLabel(
            top_info, text=f"{info['price']:.2f} TL  ({sign}%{info['change_pct']:.2f})",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=color
        ).pack(side="right", padx=20, pady=10)

        body = ctk.CTkFrame(self.main_content, fg_color="transparent")
        body.grid(row=1, column=0, rowspan=2, sticky="nsew")
        body.grid_columnconfigure(0, weight=4)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left_panel = ctk.CTkFrame(body, fg_color=CARD_COLOR, corner_radius=8)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_panel.grid_rowconfigure(2, weight=1)
        left_panel.grid_columnconfigure(0, weight=1)

        controls = ctk.CTkFrame(left_panel, fg_color="#1E2329", corner_radius=6)
        controls.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))

        ctk.CTkSegmentedButton(
            controls, values=["Mum", "Çizgi"], variable=self.chart_type,
            selected_color=ACCENT_COLOR, selected_hover_color=ACCENT_HOVER,
            text_color=TEXT_COLOR, command=lambda _: self.draw_chart(chart_area)
        ).pack(side="left", padx=6, pady=6)

        ctk.CTkSegmentedButton(
            controls, values=["1m", "5m", "15m", "30m", "1h", "1d"], variable=self.chart_interval,
            selected_color="#2B3139", text_color=TEXT_COLOR,
            command=lambda _: self.show_detail(self.current_symbol, reload_interval=True)
        ).pack(side="left", padx=6, pady=6)

        for text, var in [
            ("SMA20", self.show_sma20),
            ("SMA50", self.show_sma50),
            ("BB", self.show_bb),
            ("Hacim", self.show_volume),
            ("RSI", self.show_rsi),
        ]:
            ctk.CTkCheckBox(
                controls, text=text, variable=var,
                fg_color=ACCENT_COLOR, hover_color=ACCENT_HOVER,
                text_color=TEXT_COLOR, width=55,
                command=lambda: self.draw_chart(chart_area)
            ).pack(side="left", padx=4, pady=6)

        draw_bar = ctk.CTkFrame(left_panel, fg_color="#1E2329", corner_radius=6)
        draw_bar.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 4))

        ctk.CTkLabel(draw_bar, text="Çizim Modu:", font=ctk.CTkFont(size=12, weight="bold"), text_color=SUBTEXT_COLOR).pack(side="left", padx=(10, 6), pady=5)

        ctk.CTkSegmentedButton(
            draw_bar, values=["Gez", "Trend", "Yatay"], variable=self.draw_mode,
            selected_color=YELLOW_COLOR, selected_hover_color=ACCENT_HOVER,
            text_color=TEXT_COLOR
        ).pack(side="left", padx=6, pady=5)

        ctk.CTkButton(
            draw_bar, text="Çizimleri Temizle", width=120, height=26,
            fg_color=RED_COLOR, hover_color="#C93548", text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: self.clear_drawings(chart_area)
        ).pack(side="right", padx=10, pady=5)

        ctk.CTkLabel(
            draw_bar, text="Trend: 2 tık | Yatay: 1 tık | Zoom: Tekerlek",
            font=ctk.CTkFont(size=11), text_color=SUBTEXT_COLOR
        ).pack(side="right", padx=10)

        chart_area = ctk.CTkFrame(left_panel, fg_color=CARD_COLOR)
        chart_area.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))

        self.draw_chart(chart_area)

        metrics_frame = ctk.CTkFrame(body, fg_color=CARD_COLOR, corner_radius=8)
        metrics_frame.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(
            metrics_frame, text="Temel Veriler",
            font=ctk.CTkFont(size=15, weight="bold"), text_color=ACCENT_COLOR
        ).pack(anchor="w", padx=15, pady=(15, 10))

        metrics = [
            ("F/K Oranı", str(info["pe_ratio"])),
            ("PD/DD", str(info["pb_ratio"])),
            ("Defter Değeri", f"{info['book_value']} TL" if info["book_value"] != "N/A" else "N/A"),
            ("Hacim", format_large_number(info["volume"])),
            ("Piyasa Değeri", format_large_number(info["market_cap"])),
            ("52H En Yüksek", f"{info['high_52w']} TL" if info["high_52w"] != "N/A" else "N/A"),
            ("52H En Düşük", f"{info['low_52w']} TL" if info["low_52w"] != "N/A" else "N/A"),
        ]

        for label, val in metrics:
            row_f = ctk.CTkFrame(metrics_frame, fg_color=BG_COLOR, corner_radius=6)
            row_f.pack(fill="x", padx=12, pady=4)
            ctk.CTkLabel(row_f, text=label, text_color=SUBTEXT_COLOR, font=ctk.CTkFont(size=12)).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(row_f, text=val, text_color=TEXT_COLOR, font=ctk.CTkFont(size=12, weight="bold")).pack(side="right", padx=10, pady=8)

    def draw_chart(self, container):
        for w in container.winfo_children():
            w.destroy()

        hist = self.current_hist
        if hist is None or hist.empty:
            ctk.CTkLabel(container, text="Bu zaman diliminde grafik verisi bulunamadı.", text_color=RED_COLOR).pack(pady=40)
            return

        df = hist.copy().dropna(subset=["Open", "High", "Low", "Close"]).tail(250)
        addplots = []

        if self.show_sma20.get() and len(df) >= 20:
            sma20 = df["Close"].rolling(20).mean()
            addplots.append(mpf.make_addplot(sma20, color=YELLOW_COLOR, width=1.4))

        if self.show_sma50.get() and len(df) >= 50:
            sma50 = df["Close"].rolling(50).mean()
            addplots.append(mpf.make_addplot(sma50, color="#3B82F6", width=1.4))

        if self.show_bb.get() and len(df) >= 20:
            mid = df["Close"].rolling(20).mean()
            std = df["Close"].rolling(20).std()
            addplots.append(mpf.make_addplot(mid + 2 * std, color="#64748B", width=0.9, linestyle="--"))
            addplots.append(mpf.make_addplot(mid - 2 * std, color="#64748B", width=0.9, linestyle="--"))

        panel_idx = 2 if self.show_volume.get() else 1
        has_rsi = self.show_rsi.get() and len(df) >= 15
        if has_rsi:
            rsi = calculate_rsi(df["Close"], 14)
            addplots.append(mpf.make_addplot(rsi, panel=panel_idx, color="#A855F7", width=1.2, ylabel="RSI"))
            addplots.append(mpf.make_addplot([70] * len(df), panel=panel_idx, color=RED_COLOR, linestyle="--", width=0.8))
            addplots.append(mpf.make_addplot([30] * len(df), panel=panel_idx, color=GREEN_COLOR, linestyle="--", width=0.8))

        mc = mpf.make_marketcolors(
            up=GREEN_COLOR, down=RED_COLOR,
            edge="inherit", wick="inherit", volume="in"
        )
        style = mpf.make_mpf_style(
            base_mpf_style="nightclouds",
            marketcolors=mc,
            facecolor=BG_COLOR,
            figcolor=CARD_COLOR,
            edgecolor="#2B3139",
            gridcolor="#1F262E",
            gridstyle="--"
        )

        chart_kind = "candle" if self.chart_type.get() == "Mum" else "line"
        fig, axes = mpf.plot(
            df,
            type=chart_kind,
            style=style,
            volume=self.show_volume.get(),
            addplot=addplots if addplots else None,
            returnfig=True,
            figsize=(8.5, 4.8),
            panel_ratios=(4, 1, 1.3) if (self.show_volume.get() and has_rsi)
            else ((4, 1.3) if (self.show_volume.get() or has_rsi) else (1,)),
            tight_layout=True,
            warn_too_much_data=1000
        )

        total_bars = len(df)
        if total_bars > 80:
            axes[0].set_xlim(total_bars - 80, total_bars + 2)

        for (x1, y1), (x2, y2) in self.drawn_lines:
            axes[0].plot([x1, x2], [y1, y2], color=YELLOW_COLOR, linewidth=1.8)
        for y_val in self.drawn_hlines:
            axes[0].axhline(y=y_val, color="#38BDF8", linestyle="--", linewidth=1.2)
            axes[0].text(
                axes[0].get_xlim()[0] + 1, y_val, f" {y_val:.2f}",
                color="#38BDF8", fontsize=8, va="bottom", fontweight="bold"
            )

        canvas = FigureCanvasTkAgg(fig, master=container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        blit_state = {"bg": None}
        preview_line, = axes[0].plot([], [], color=YELLOW_COLOR, linewidth=1.6, linestyle="--", animated=True)

        def capture_bg():
            canvas.draw()
            blit_state["bg"] = canvas.copy_from_bbox(axes[0].bbox)

        def on_resize(event):
            blit_state["bg"] = None

        capture_bg()

        def update_ylim(xmin, xmax):
            i_min = max(0, int(xmin))
            i_max = min(total_bars, int(xmax) + 1)
            if i_max > i_min:
                visible = df.iloc[i_min:i_max]
                y_low = visible["Low"].min()
                y_high = visible["High"].max()
                pad = (y_high - y_low) * 0.08 if y_high != y_low else 1
                axes[0].set_ylim(y_low - pad, y_high + pad)

        def on_scroll(event):
            if event.inaxes != axes[0] or event.xdata is None:
                return
            cur_xlim = axes[0].get_xlim()
            cur_width = cur_xlim[1] - cur_xlim[0]
            scale_factor = 0.8 if event.button == "up" else 1.25
            new_width = max(15, min(total_bars + 10, cur_width * scale_factor))
            rel_x = (cur_xlim[1] - event.xdata) / cur_width
            new_xmin = max(-2, event.xdata - new_width * (1 - rel_x))
            new_xmax = min(total_bars + 5, event.xdata + new_width * rel_x)
            axes[0].set_xlim([new_xmin, new_xmax])
            update_ylim(new_xmin, new_xmax)
            capture_bg()

        drag_state = {"dragging": False, "start_px": None, "start_xlim": None}
        trend_state = {"first_pt": None}

        def on_press(event):
            if event.inaxes != axes[0] or event.button != 1:
                return
            mode = self.draw_mode.get()

            if mode == "Gez" and event.x is not None:
                drag_state["dragging"] = True
                drag_state["start_px"] = event.x
                drag_state["start_xlim"] = axes[0].get_xlim()

            elif mode == "Yatay" and event.ydata is not None:
                y_val = float(event.ydata)
                self.drawn_hlines.append(y_val)
                axes[0].axhline(y=y_val, color="#38BDF8", linestyle="--", linewidth=1.2)
                axes[0].text(
                    axes[0].get_xlim()[0] + 1, y_val, f" {y_val:.2f}",
                    color="#38BDF8", fontsize=8, va="bottom", fontweight="bold"
                )
                capture_bg()

            elif mode == "Trend" and event.xdata is not None and event.ydata is not None:
                if trend_state["first_pt"] is None:
                    trend_state["first_pt"] = (float(event.xdata), float(event.ydata))
                    if blit_state["bg"] is None:
                        capture_bg()
                    preview_line.set_data([event.xdata], [event.ydata])
                    canvas.restore_region(blit_state["bg"])
                    axes[0].draw_artist(preview_line)
                    canvas.blit(axes[0].bbox)
                else:
                    p1 = trend_state["first_pt"]
                    p2 = (float(event.xdata), float(event.ydata))
                    self.drawn_lines.append((p1, p2))
                    preview_line.set_data([], [])
                    axes[0].plot([p1[0], p2[0]], [p1[1], p2[1]], color=YELLOW_COLOR, linewidth=1.8)
                    trend_state["first_pt"] = None
                    capture_bg()

        def on_motion(event):
            mode = self.draw_mode.get()

            if mode == "Trend" and trend_state["first_pt"] is not None:
                if event.inaxes == axes[0] and event.xdata is not None and event.ydata is not None:
                    if blit_state["bg"] is None:
                        capture_bg()
                    p1 = trend_state["first_pt"]
                    preview_line.set_data([p1[0], event.xdata], [p1[1], event.ydata])
                    canvas.restore_region(blit_state["bg"])
                    axes[0].draw_artist(preview_line)
                    canvas.blit(axes[0].bbox)
                return

            if not drag_state["dragging"] or event.x is None:
                return
            bbox = axes[0].get_window_extent()
            if bbox.width <= 0:
                return
            cur_xmin, cur_xmax = drag_state["start_xlim"]
            width = cur_xmax - cur_xmin
            dx_px = event.x - drag_state["start_px"]
            dx_data = (dx_px / bbox.width) * width
            new_xmin = cur_xmin - dx_data
            new_xmax = cur_xmax - dx_data
            if new_xmin < -2:
                new_xmin = -2
                new_xmax = -2 + width
            elif new_xmax > total_bars + 5:
                new_xmax = total_bars + 5
                new_xmin = total_bars + 5 - width
            axes[0].set_xlim(new_xmin, new_xmax)
            update_ylim(new_xmin, new_xmax)
            canvas.draw_idle()

        def on_release(event):
            if drag_state["dragging"]:
                drag_state["dragging"] = False
                capture_bg()

        canvas.mpl_connect("scroll_event", on_scroll)
        canvas.mpl_connect("button_press_event", on_press)
        canvas.mpl_connect("motion_notify_event", on_motion)
        canvas.mpl_connect("button_release_event", on_release)
        canvas.mpl_connect("resize_event", on_resize)

        toolbar = NavigationToolbar2Tk(canvas, container)
        toolbar.config(background=CARD_COLOR)
        toolbar._message_label.config(background=CARD_COLOR, foreground=TEXT_COLOR)
        for btn in toolbar.winfo_children():
            try:
                btn.config(background=CARD_COLOR)
            except Exception:
                pass
        toolbar.update()
        plt.close(fig)

    # --- 3. HABERLER ---
    def show_news(self, symbol=None):
        self.clear_content()
        active_sym = symbol.upper() if symbol else None

        header = ctk.CTkFrame(self.main_content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        title_text = f"{active_sym} Haberleri" if active_sym else "Piyasa Haberleri"
        ctk.CTkLabel(
            header, text=title_text,
            font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXT_COLOR
        ).pack(side="left")

        btn_group = ctk.CTkFrame(header, fg_color="transparent")
        btn_group.pack(side="right")

        news_entry = ctk.CTkEntry(
            btn_group, placeholder_text="Hisse (ör: ASELS)", width=120,
            fg_color=BG_COLOR, border_color="#2B3139", text_color=TEXT_COLOR
        )
        news_entry.pack(side="left", padx=(0, 6))
        news_entry.bind("<Return>", lambda e: self.show_news(news_entry.get().strip().upper() or None))

        ctk.CTkButton(
            btn_group, text="Getir", width=65,
            fg_color="#2B3139", hover_color=ACCENT_COLOR, text_color=TEXT_COLOR,
            command=lambda: self.show_news(news_entry.get().strip().upper() or None)
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_group, text="Genel BIST", width=105,
            fg_color=ACCENT_COLOR if not active_sym else "#2B3139",
            text_color="#000000" if not active_sym else TEXT_COLOR,
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self.show_news(None)
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_group, text=f"{self.current_symbol} Haberleri", width=130,
            fg_color=ACCENT_COLOR if active_sym else "#2B3139",
            text_color="#000000" if active_sym else TEXT_COLOR,
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self.show_news(self.current_symbol)
        ).pack(side="left")

        news_frame = ctk.CTkScrollableFrame(self.main_content, fg_color=CARD_COLOR, corner_radius=8)
        news_frame.grid(row=1, column=0, rowspan=2, sticky="nsew")

        loading = ctk.CTkLabel(
            news_frame, text="Haberler yükleniyor...",
            text_color=SUBTEXT_COLOR, font=ctk.CTkFont(size=14)
        )
        loading.pack(pady=40)

        def fetch():
            items = get_stock_news(symbol=active_sym)
            self.after(0, lambda: self.render_news_list(news_frame, items))

        threading.Thread(target=fetch, daemon=True).start()

    def render_news_list(self, container, items):
        for w in container.winfo_children():
            w.destroy()

        if not items:
            ctk.CTkLabel(
                container, text="Haber bulunamadı veya bağlantı hatası oluştu.",
                text_color=RED_COLOR, font=ctk.CTkFont(size=14, weight="bold")
            ).pack(pady=40)
            return

        for n in items:
            card = ctk.CTkFrame(container, fg_color=BG_COLOR, corner_radius=8, border_width=1, border_color="#2B3139")
            card.pack(fill="x", padx=12, pady=6)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 4))

            ctk.CTkLabel(
                top, text=n["source"],
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=ACCENT_COLOR
            ).pack(side="left")

            ctk.CTkLabel(
                top, text=n["date"],
                font=ctk.CTkFont(size=11),
                text_color=SUBTEXT_COLOR
            ).pack(side="right")

            ctk.CTkLabel(
                card, text=n["title"],
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=TEXT_COLOR,
                wraplength=920,
                justify="left",
                anchor="w"
            ).pack(fill="x", padx=14, pady=(0, 8))

            if n["link"]:
                ctk.CTkButton(
                    card, text="Haberi Aç →", width=110, height=28,
                    fg_color="#2B3139", hover_color=ACCENT_COLOR,
                    text_color=TEXT_COLOR,
                    font=ctk.CTkFont(size=12),
                    command=lambda url=n["link"]: webbrowser.open(url)
                ).pack(anchor="e", padx=14, pady=(0, 10))

    # --- 4. AI ANALİZ ASİSTANI (FAZ 5 — LOKAL CHATBOT) ---
    def show_ai(self, symbol=None):
        self.clear_content()
        if symbol:
            self.current_symbol = symbol.upper()

        header = ctk.CTkFrame(self.main_content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(
            header, text=f"AI Analiz Asistanı — {self.current_symbol}",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=ACCENT_COLOR
        ).pack(side="left")

        sym_bar = ctk.CTkFrame(header, fg_color="transparent")
        sym_bar.pack(side="right")

        ai_sym_entry = ctk.CTkEntry(
            sym_bar, placeholder_text="Hisse (ör: THYAO)", width=130,
            fg_color=BG_COLOR, border_color="#2B3139", text_color=TEXT_COLOR
        )
        ai_sym_entry.pack(side="left", padx=(0, 6))
        ai_sym_entry.bind("<Return>", lambda e: self.show_ai(ai_sym_entry.get().strip().upper() or self.current_symbol))

        ctk.CTkButton(
            sym_bar, text="Analiz Et", width=95,
            fg_color=ACCENT_COLOR, hover_color=ACCENT_HOVER, text_color="#000000",
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self.show_ai(ai_sym_entry.get().strip().upper() or self.current_symbol)
        ).pack(side="left")

        report_frame = ctk.CTkFrame(self.main_content, fg_color=CARD_COLOR, corner_radius=8)
        report_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        report_box = ctk.CTkTextbox(
            report_frame, height=195, fg_color=CARD_COLOR, text_color=TEXT_COLOR,
            font=ctk.CTkFont(size=13), wrap="word"
        )
        report_box.pack(fill="both", expand=True, padx=12, pady=10)
        report_box.insert("end", f"{self.current_symbol} için teknik ve temel veriler analiz ediliyor, lütfen bekle...")
        report_box.configure(state="disabled")

        chat_container = ctk.CTkFrame(self.main_content, fg_color=CARD_COLOR, corner_radius=8)
        chat_container.grid(row=2, column=0, sticky="nsew")
        chat_container.grid_rowconfigure(0, weight=1)
        chat_container.grid_columnconfigure(0, weight=1)

        chat_log = ctk.CTkTextbox(
            chat_container, fg_color=BG_COLOR, text_color=TEXT_COLOR,
            font=ctk.CTkFont(size=13), wrap="word"
        )
        chat_log.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=12, pady=(12, 8))
        chat_log.insert("end", "AI Asistan: Merhaba! Yukarıdaki rapor yüklendikten sonra bana destek/direnç, RSI, trend, F/K veya haberler hakkında istediğin gibi sorabilirsin.\n\n")
        chat_log.configure(state="disabled")

        ai_context = {}

        def send_question(event=None):
            q = question_entry.get().strip()
            if not q:
                return
            question_entry.delete(0, "end")
            answer = self.chatbot.reply(q, ai_context)
            chat_log.configure(state="normal")
            chat_log.insert("end", f"Sen: {q}\n")
            chat_log.insert("end", f"AI Asistan: {answer}\n\n")
            chat_log.see("end")
            chat_log.configure(state="disabled")

        question_entry = ctk.CTkEntry(
            chat_container,
            placeholder_text=f"{self.current_symbol} hakkında sor (örn: RSI ne durumda, destek neresi, haberler neler?)...",
            fg_color=BG_COLOR, border_color="#2B3139", text_color=TEXT_COLOR, height=36
        )
        question_entry.grid(row=1, column=0, sticky="ew", padx=(12, 8), pady=(0, 12))
        question_entry.bind("<Return>", send_question)

        send_btn = ctk.CTkButton(
            chat_container, text="Sor", width=90, height=36,
            fg_color=ACCENT_COLOR, hover_color=ACCENT_HOVER, text_color="#000000",
            font=ctk.CTkFont(weight="bold"),
            command=send_question
        )
        send_btn.grid(row=1, column=1, padx=(0, 12), pady=(0, 12))

        def fetch_and_analyze():
            info = get_stock_info(self.current_symbol)
            hist = get_stock_history(self.current_symbol, interval="1d")
            news = get_stock_news(symbol=self.current_symbol, max_items=5)
            report_text, ctx = self.build_ai_analysis(self.current_symbol, info, hist)
            ctx["news_titles"] = [n["title"] for n in news]
            ai_context.update(ctx)

            def update_ui():
                report_box.configure(state="normal")
                report_box.delete("1.0", "end")
                report_box.insert("end", report_text)
                report_box.configure(state="disabled")

            self.after(0, update_ui)

        threading.Thread(target=fetch_and_analyze, daemon=True).start()

    def build_ai_analysis(self, symbol, info, hist):
        """Teknik ve temel verileri analiz edip yapılandırılmış Türkçe rapor üretir."""
        if "error" in info or hist is None or hist.empty:
            return f"⚠ {symbol} için yeterli veri alınamadı. Hisse kodunu kontrol edip tekrar dene.", {}

        df = hist.dropna(subset=["Close", "High", "Low"]).copy()
        close = df["Close"]
        price = float(close.iloc[-1])

        sma20 = float(close.rolling(20).mean().iloc[-1]) if len(df) >= 20 else price
        sma50 = float(close.rolling(50).mean().iloc[-1]) if len(df) >= 50 else price
        rsi_val = float(calculate_rsi(close, 14).iloc[-1]) if len(df) >= 15 else 50.0

        recent_low = float(df["Low"].tail(20).min())
        recent_high = float(df["High"].tail(20).max())

        std20 = float(close.rolling(20).std().iloc[-1]) if len(df) >= 20 else 0.0
        bb_upper = sma20 + 2 * std20
        bb_lower = sma20 - 2 * std20

        if price > sma20 and sma20 > sma50:
            trend_msg = "Güçlü Yükseliş Trendi (Fiyat > SMA20 > SMA50)"
            score = 2
        elif price > sma20:
            trend_msg = "Kısa Vadeli Pozitif (Fiyat > SMA20)"
            score = 1
        elif price < sma20 and sma20 < sma50:
            trend_msg = "Düşüş Eğilimi (Fiyat < SMA20 < SMA50)"
            score = -2
        else:
            trend_msg = "Yatay / Kararsız Seyir"
            score = 0

        if rsi_val >= 70:
            rsi_msg = f"{rsi_val:.1f} — Aşırı Alım Bölgesi (Kâr satışı riski)"
            score -= 1
        elif rsi_val <= 30:
            rsi_msg = f"{rsi_val:.1f} — Aşırı Satım Bölgesi (Tepki yükselişi potansiyeli)"
            score += 1
        else:
            rsi_msg = f"{rsi_val:.1f} — Nötr / Dengeli Bölge"

        if score >= 2:
            summary = "TEKNİK GÖRÜNÜM: POZİTİF (Momentum güçlü, destek seviyeleri takip edilmeli)"
        elif score <= -2:
            summary = "TEKNİK GÖRÜNÜM: ZAYIF (Satış baskısı hakim, dip onayı beklenebilir)"
        else:
            summary = "TEKNİK GÖRÜNÜM: NÖTR / İZLEME (Kırılım yönü beklenmeli)"

        report = (
            f"📊 {symbol} AI Teknik & Temel Özet ({info['price']:.2f} TL | %{info['change_pct']:+.2f})\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"• Trend Durumu  : {trend_msg}\n"
            f"• RSI (14)      : {rsi_msg}\n"
            f"• Hareketli Ort.: SMA20 = {sma20:.2f} TL | SMA50 = {sma50:.2f} TL\n"
            f"• Bollinger     : Alt {bb_lower:.2f} TL  —  Üst {bb_upper:.2f} TL\n"
            f"• Yakın Destek  : {recent_low:.2f} TL  |  Yakın Direnç: {recent_high:.2f} TL\n"
            f"• Temel Çarpan  : F/K = {info['pe_ratio']}  |  PD/DD = {info['pb_ratio']}  |  52H: {info['low_52w']}–{info['high_52w']} TL\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 {summary}\n"
            f"(Not: Bu analiz yatırım tavsiyesi değildir, algoritmik göstergelere dayalı özet bilgidir.)"
        )

        ctx = {
            "symbol": symbol,
            "price": price,
            "sma20": sma20,
            "sma50": sma50,
            "rsi": rsi_val,
            "support": recent_low,
            "resistance": recent_high,
            "bb_upper": bb_upper,
            "bb_lower": bb_lower,
            "pe": info["pe_ratio"],
            "pb": info["pb_ratio"],
            "trend": trend_msg,
            "summary": summary,
        }
        return report, ctx


if __name__ == "__main__":
    app = BorsaApp()
    app.mainloop()
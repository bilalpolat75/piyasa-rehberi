BIST_SECTORS = {
    "Bankacılık": [
        "AKBNK", "GARAN", "ISCTR", "YKBNK", "VAKBN", "HALKB", "TSKB", "SKBNK",
        "ALBRK", "ICBCT", "KLNMA", "QNBFB",
    ],
    "Havacılık & Ulaştırma": [
        "THYAO", "PGSUS", "TAVHL", "CLEBI", "GSDHO", "RYSAS", "BEYAZ", "GRSEL",
        "PASEU", "PLTUR", "TLMAN",
    ],
    "Savunma & Teknoloji": [
        "ASELS", "TCELL", "TTKOM", "LOGO", "NETAS", "INDES", "ARENA", "ESCOM",
        "KFEIN", "FONET", "MIATK", "REEDR", "SDTTR", "ALTNY", "ALCTL", "VBTYZ",
        "ARDYZ", "PAPIL", "PKART", "SMART", "DESPC", "DGATE", "INGRM",
    ],
    "Enerji & Elektrik": [
        "AKSEN", "ALFAS", "ASTOR", "AYDEM", "BIOEN", "CANTE", "CWENE", "EKSUN",
        "ENERY", "ENJSA", "EUPWR", "GESAN", "GWIND", "HUNER", "KARYE", "KONTR",
        "MAGEN", "NATEN", "ODAS", "SMRTG", "TATEN", "YEOTK", "ZOREN", "AEN",
        "AKENR", "AYEN", "ESEN", "MOGAN", "NTGAZ",
    ],
    "Holding & Finans": [
        "KCHOL", "SAHOL", "SISE", "ENKAI", "DOHOL", "AGHOL", "ALARK", "TKFEN",
        "GSDDE", "BVSAN", "EKGYO", "ISFIN", "VAKFN", "GARFA", "ISYAT", "ANSGR",
        "AKGRT", "TURSG", "AGESA", "ANHYT", "RAYSG", "GLYHO", "INVEO", "INVES",
        "NTHOL", "OYAKC", "VERUS", "YEOTK",
    ],
    "Otomotiv & Yan Sanayi": [
        "FROTO", "TOASO", "TTRAK", "OTKAR", "DOAS", "ASUZU", "BRISA", "GOODY",
        "KARSN", "TMSN", "EGEEN", "BFRET", "JANTS", "KARSAN", "BFREN", "FMIZP",
        "PARSN", "DITAS",
    ],
    "Demir Çelik & Maden": [
        "EREGL", "ISDMR", "KRDMD", "KRDMA", "KRDMB", "KOZAL", "KOZAA", "IPEKE",
        "BRSAN", "CEMTS", "CUSAN", "DMSAS", "EMKEL", "ERBOS", "IZMDC", "KCAER",
        "KOPOL", "SARKY", "TUCLK", "YAYLA", "CVKMD", "PRKME",
    ],
    "Kimya, Petrol & İlaç": [
        "TUPRS", "PETKM", "SASA", "HEKTS", "AKSA", "ALKA", "BAGFS", "DEVA",
        "ECILC", "EGGUB", "GUBRF", "KMPUR", "MRSHL", "NUHCM", "POLHO", "SELEC",
        "TRCAS", "AYGAZ", "KORTS", "DYOBY", "ALKIM", "KIMMR", "ONCSM", "RTALB",
    ],
    "Gıda, İçecek & Perakende": [
        "BIMAS", "MGROS", "SOKM", "CCOLA", "AEFES", "ULKER", "TATGD", "PNSUT",
        "BANVT", "KERVT", "MAVI", "VAKKO", "DESA", "YATAS", "DOAS", "BIZIM",
        "CRFSA", "SUWEN", "KOTON", "TBORG", "KAYSE", "OBASE", "BYDNR", "GOKNR",
        "EKSUN", "TUKAS", "MERKO", "KRSTL", "FRIGO", "KNFRT",
    ],
    "İnşaat, Çimento & GYO": [
        "EKGYO", "ENKAI", "OYAKC", "CIMSA", "AKCNS", "BUCIM", "NUHCM", "BTCIM",
        "AFYON", "BASCM", "BSOKE", "ISGYO", "TRGYO", "SNGYO", "KLGYO", "ZRGYO",
        "HLGYO", "ALGYO", "OZGYO", "PEGYO", "PSGYO", "AKFGY", "AYCES", "MAALT",
        "YYAPI", "EMLAK", "BOBET", "KLRHO", "SURGY", "TABGD", "KZBGY", "AHSGY",
    ],
}

# Tüm benzersiz hisselerin listesi
ALL_BIST_SYMBOLS = sorted(list({sym for syms in BIST_SECTORS.values() for sym in syms}))
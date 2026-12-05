"""Free news: Yahoo Finance (per-ticker) and Google News RSS (market topics / any search).

Each headline is tagged with the themes it touches and the parts of the market those themes usually move,
so even without AI commentary you get a 'why this matters' hint.
"""
import email.utils
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import quote_plus

import requests
import streamlit as st
import yfinance as yf

from universe import ASSETS

UA = {"User-Agent": "Mozilla/5.0 (personal investing dashboard)"}

TOPICS = {
    "Markets today": "stock market today",
    "Fed & interest rates": "Federal Reserve interest rates",
    "Inflation & jobs": "inflation CPI jobs report",
    "AI & big tech": "AI stocks Nvidia Microsoft Alphabet",
    "Earnings": "earnings report stock",
    "IPOs": "IPO stock market debut",
    "Trade, tariffs & geopolitics": "tariffs trade war markets",
    "Oil & energy": "oil prices OPEC",
    "Crypto": "bitcoin crypto market",
    "Housing & real estate": "mortgage rates housing market",
}

# theme -> (keyword regex, plain-English why-it-matters, tickers usually affected)
THEMES = [
    ("Interest rates", r"\b(fed|fomc|powell|rate cut|rate hike|interest rate|treasury yield|yields?|bond market)\b",
     "Rates are the 'gravity' of markets: lower rates lift bond prices, REITs, small caps and growth/tech stocks; "
     "higher rates do the opposite and raise CD/savings yields.",
     ["TLT", "BND", "VNQ", "IWM", "QQQ", "SGOV"]),
    ("Inflation", r"\b(inflation|cpi|pce|prices rose|consumer prices)\b",
     "Hotter inflation usually means the Fed keeps rates higher for longer - bad for bonds and expensive growth "
     "stocks, better for TIPS, commodities, and energy.",
     ["TIP", "TLT", "GLD", "XLE", "QQQ"]),
    ("Jobs / economy", r"\b(jobs report|payrolls|unemployment|gdp|recession|layoffs|consumer spending|retail sales)\b",
     "A weakening economy raises recession odds (bad for earnings, small caps, junk bonds) but can bring rate "
     "cuts (good for bonds). A strong economy helps earnings but can keep rates high.",
     ["IWM", "HYG", "XLF", "BND", "VOO"]),
    ("AI / semiconductors", r"\b(ai|artificial intelligence|nvidia|chip|semiconductor|gpu|data center|openai|anthropic)\b",
     "AI spending is the biggest single driver of big-tech and chip stocks right now; those companies are a large "
     "share of the S&P 500 and Nasdaq-100, so AI news moves 'the market' too.",
     ["NVDA", "SMH", "AMD", "AVGO", "MSFT", "QQQ", "XLU"]),
    ("Leadership change", r"\b(ceo|chief executive|steps down|resign|succession|fired|ousted|founder)\b",
     "Leadership changes add uncertainty. Markets often punish surprise exits of founder/visionary CEOs, and "
     "reward replacements seen as more disciplined. The effect is largest on the single stock.",
     []),
    ("IPO", r"\b(ipo|initial public offering|goes public|going public|debut|listing|s-1)\b",
     "IPOs let the public buy into private companies. First-day pops are common but many IPOs underperform over "
     "the next 1-3 years; big IPOs also signal how hungry investors are for risk.",
     []),
    ("Earnings", r"\b(earnings|quarterly results|revenue|guidance|eps|beat estimates|missed estimates)\b",
     "Stocks move on earnings vs. *expectations*, not on good or bad results alone. Guidance about the next "
     "quarter often matters more than the quarter just reported.",
     []),
    ("Trade / tariffs / geopolitics", r"\b(tariff|trade war|sanction|china|export control|war|conflict|election)\b",
     "Trade barriers raise costs and hit multinationals, international stocks, and chipmakers selling to China; "
     "geopolitical stress tends to lift gold, the dollar, and Treasuries.",
     ["VXUS", "VWO", "SMH", "GLD"]),
    ("Oil / energy", r"\b(oil|crude|opec|natural gas|gasoline|energy prices)\b",
     "Higher oil helps energy stocks but acts like a tax on consumers and can push inflation up.",
     ["XLE", "CL=F"]),
    ("Crypto", r"\b(bitcoin|crypto|ethereum|stablecoin|coinbase)\b",
     "Crypto trades on liquidity and risk appetite; regulation and ETF flows are the big swing factors.",
     ["BTC-USD", "ETH-USD"]),
    ("Housing", r"\b(mortgage|housing|home sales|homebuilder|real estate)\b",
     "Housing is very rate-sensitive; mortgage rates follow the 10-year Treasury yield.",
     ["VNQ"]),
]

_ALIASES = {"GOOGL": r"alphabet|google", "JNJ": r"johnson & johnson|j&j", "BRK-B": r"berkshire|buffett",
            "META": r"meta platforms|\bmeta\b|facebook|instagram", "V": r"visa inc|\bvisa\b(?! (rules|policy|applicants))",
            "KO": r"coca-cola|coke"}
_NAME_PATTERNS = {t: re.compile(r"\b(" + _ALIASES.get(t, re.escape(v[0].split(" (")[0].split()[0])) + r")\b", re.I)
                  for t, v in ASSETS.items() if v[1] == "Individual stock"}


def tag(text: str) -> dict:
    """Which themes and tickers a headline touches."""
    themes, tickers = [], set()
    low = text.lower()
    for name, pat, why, tk in THEMES:
        if re.search(pat, low):
            themes.append((name, why))
            tickers.update(tk)
    for t, pat in _NAME_PATTERNS.items():
        if pat.search(text) or re.search(rf"\b{re.escape(t)}\b", text):
            tickers.add(t)
    return {"themes": themes, "tickers": sorted(tickers)}


def _parse_rss(xml_text: str, limit: int):
    out = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = item.findtext("link") or ""
        src_el = item.find("source")
        source = src_el.text if src_el is not None else ""
        if not source and " - " in title:
            title, source = title.rsplit(" - ", 1)
        elif source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        pub = item.findtext("pubDate")
        try:
            when = email.utils.parsedate_to_datetime(pub)
        except Exception:
            when = None
        out.append({"title": title, "link": link, "source": source, "time": when})
        if len(out) >= limit:
            break
    return out


@st.cache_data(ttl=60 * 10, show_spinner=False)
def google_news(query: str, limit: int = 15, days: int = 2):
    url = (f"https://news.google.com/rss/search?q={quote_plus(query)}+when:{days}d"
           f"&hl=en-US&gl=US&ceid=US:en")
    try:
        r = requests.get(url, headers=UA, timeout=15)
        items = _parse_rss(r.text, limit)
    except Exception:
        items = []
    items.sort(key=lambda x: x["time"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return items


@st.cache_data(ttl=60 * 10, show_spinner=False)
def ticker_news(ticker: str, limit: int = 10):
    items = []
    try:
        for n in yf.Search(ticker, news_count=limit).news:
            ts = n.get("providerPublishTime")
            items.append({
                "title": n.get("title", ""),
                "link": n.get("link", ""),
                "source": n.get("publisher", ""),
                "time": datetime.fromtimestamp(ts, tz=timezone.utc) if ts else None,
            })
    except Exception:
        pass
    if not items:  # fallback
        items = google_news(f"{ticker} stock", limit=limit, days=7)
    return items


def ago(t) -> str:
    if not t:
        return ""
    secs = (datetime.now(timezone.utc) - t).total_seconds()
    if secs < 3600:
        return f"{int(secs // 60)}m ago"
    if secs < 86400:
        return f"{int(secs // 3600)}h ago"
    return f"{int(secs // 86400)}d ago"

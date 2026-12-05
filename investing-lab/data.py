"""Free data sources, cached so the app stays fast and polite to the providers.

- Prices / fundamentals: Yahoo Finance via yfinance (quotes ~real-time to 15-min delayed depending on exchange)
- Rates / inflation: FRED (St. Louis Fed) public CSV endpoint, no key needed
"""
import io
import warnings

import numpy as np
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

warnings.filterwarnings("ignore")

UA = {"User-Agent": "Mozilla/5.0 (personal investing dashboard)"}


@st.cache_data(ttl=60 * 60 * 6, show_spinner=False)
def history(ticker: str, period: str = "max") -> pd.Series:
    """Daily adjusted close (dividends reinvested), as a Series. Empty Series on failure."""
    try:
        df = yf.Ticker(ticker).history(period=period, auto_adjust=True)
        s = df["Close"].dropna()
        s.index = s.index.tz_localize(None)
        return s
    except Exception:
        return pd.Series(dtype=float)


# Older mutual funds that track (nearly) the same thing as a newer ETF. Used ONLY for simulations, so the
# resampled history includes 1987, 2000-02, 2008 and other stress periods the ETF itself never lived through.
PROXIES = {
    "VOO": "VFINX", "VTI": "VTSMX", "BND": "VBMFX", "TLT": "VUSTX", "VXUS": "VGTSX", "VEA": "VTMGX",
    "VWO": "VEIEX", "VNQ": "VGSIX", "XLK": "FSPTX", "SMH": "FSELX", "XLE": "VGENX", "XLV": "VGHCX",
    "LQD": "VWESX", "HYG": "VWEHX",
}


def sim_history(ticker: str):
    """(price series, note) for simulations: the ETF's own history, extended back with its proxy fund."""
    own = history(ticker)
    proxy = PROXIES.get(ticker)
    if not proxy or own.empty:
        return own, ""
    ph = history(proxy)
    if ph.empty or ph.index[0] >= own.index[0]:
        return own, ""
    before = ph[ph.index < own.index[0]]
    scale = own.iloc[0] / ph[ph.index <= own.index[0]].iloc[-1]
    spliced = pd.concat([before * scale, own])
    return spliced, f"{ticker} history before {own.index[0]:%Y} filled in with {proxy} (a similar older fund)."


@st.cache_data(ttl=60, show_spinner=False)
def quotes(tickers: tuple) -> pd.DataFrame:
    """Latest price and day change for a batch of tickers. Refreshes every 60s."""
    rows = []
    try:
        df = yf.download(list(tickers), period="5d", interval="1d", progress=False,
                         auto_adjust=False, group_by="ticker", threads=True)
    except Exception:
        df = None
    for t in tickers:
        last = prev = np.nan
        try:
            closes = df[t]["Close"].dropna() if df is not None and len(tickers) > 1 else df["Close"].dropna()
            last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
        except Exception:
            pass
        # intraday last price is fresher than the daily bar
        try:
            fi = yf.Ticker(t).fast_info
            lp = fi["lastPrice"]
            if lp and not np.isnan(lp):
                last = float(lp)
            pc = fi["previousClose"]
            if pc and not np.isnan(pc):
                prev = float(pc)
        except Exception:
            pass
        chg = (last / prev - 1) if prev and not np.isnan(prev) else np.nan
        rows.append({"ticker": t, "price": last, "prev": prev, "change": chg})
    return pd.DataFrame(rows).set_index("ticker")


@st.cache_data(ttl=60 * 5, show_spinner=False)
def intraday(ticker: str) -> pd.Series:
    try:
        df = yf.Ticker(ticker).history(period="1d", interval="5m")
        s = df["Close"].dropna()
        s.index = s.index.tz_localize(None)
        return s
    except Exception:
        return pd.Series(dtype=float)


@st.cache_data(ttl=60 * 60 * 12, show_spinner=False)
def info(ticker: str) -> dict:
    """Company / fund fundamentals. Yahoo sometimes rate-limits this; returns {} on failure."""
    try:
        return yf.Ticker(ticker).info or {}
    except Exception:
        return {}


@st.cache_data(ttl=60 * 60 * 6, show_spinner=False)
def fred(series_id: str) -> pd.Series:
    """A FRED series (e.g. DGS10 = 10-yr Treasury yield, CPIAUCSL = CPI)."""
    try:
        r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
                         headers=UA, timeout=15)
        df = pd.read_csv(io.StringIO(r.text))
        df.columns = ["date", "value"]
        df["date"] = pd.to_datetime(df["date"])
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        return df.dropna().set_index("date")["value"]
    except Exception:
        return pd.Series(dtype=float)


def latest(series: pd.Series, default=np.nan):
    return float(series.iloc[-1]) if len(series) else default


@st.cache_data(ttl=60 * 60 * 6, show_spinner=False)
def macro_snapshot() -> dict:
    """Key economic numbers that drive almost every asset."""
    cpi = fred("CPIAUCSL")
    infl = float(cpi.iloc[-1] / cpi.iloc[-13] - 1) * 100 if len(cpi) > 13 else np.nan
    ff = fred("DFF")
    t3m, t2, t10 = fred("DGS3MO"), fred("DGS2"), fred("DGS10")
    unemp = fred("UNRATE")
    out = {
        "fed_funds": latest(ff),
        "t3m": latest(t3m),
        "t2": latest(t2),
        "t10": latest(t10),
        "inflation_yoy": infl,
        "unemployment": latest(unemp),
        "fed_funds_6m_ago": float(ff.iloc[-180]) if len(ff) > 180 else np.nan,
        "t10_3m_ago": float(t10.iloc[-63]) if len(t10) > 63 else np.nan,
        "cpi_date": cpi.index[-1].strftime("%b %Y") if len(cpi) else "",
    }
    out["curve_2s10s"] = out["t10"] - out["t2"]
    return out

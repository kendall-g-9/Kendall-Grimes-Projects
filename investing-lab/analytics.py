"""Historical statistics and Monte Carlo projections.

Projection methods
------------------
1. Historical bootstrap: resample real 12-month blocks of the asset's own monthly returns. Keeps fat tails,
   crashes, and some momentum/mean-reversion structure that a normal distribution would erase.
2. Forward-anchored: same resampled shapes and volatility, but the average return is shifted to a forward-looking
   estimate (current yield for bonds/cash; earnings yield + inflation for broad stock funds). This answers
   "what if the future average looks like what today's prices imply, not like the past?"
Fixed-rate products are deterministic: balance * (1 + APY)^years.
"""
import numpy as np
import pandas as pd

TRADING_DAYS = 252


def monthly_returns(prices: pd.Series) -> pd.Series:
    m = prices.resample("ME").last().dropna()
    return m.pct_change().dropna()


def stats(prices: pd.Series) -> dict:
    """Plain-language risk/return summary from a daily price series."""
    if prices is None or len(prices) < 60:
        return {}
    p = prices.dropna()
    years = (p.index[-1] - p.index[0]).days / 365.25
    daily = p.pct_change().dropna()
    cagr = (p.iloc[-1] / p.iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan
    vol = daily.std() * np.sqrt(TRADING_DAYS)

    running_max = p.cummax()
    dd = p / running_max - 1
    max_dd = dd.min()
    trough = dd.idxmin()
    peak = p.loc[:trough].idxmax()
    after = p.loc[trough:]
    recovered = after[after >= p.loc[peak]]
    recovery_days = (recovered.index[0] - trough).days if len(recovered) else None

    def ret_over(days):
        if len(p) <= days:
            return np.nan
        return p.iloc[-1] / p.iloc[-days - 1] - 1

    yearly = p.resample("YE").last().pct_change().dropna()
    roll_1y = (p / p.shift(TRADING_DAYS) - 1).dropna()

    ma200 = p.rolling(200).mean().iloc[-1] if len(p) >= 200 else np.nan
    return {
        "start": p.index[0],
        "years": years,
        "price": float(p.iloc[-1]),
        "cagr": cagr,
        "vol": vol,
        "sharpe_like": (cagr - 0.03) / vol if vol else np.nan,  # vs ~3% long-run cash
        "max_dd": max_dd,
        "max_dd_peak": peak,
        "max_dd_trough": trough,
        "recovery_days": recovery_days,
        "current_dd": float(dd.iloc[-1]),
        "ret_1m": ret_over(21),
        "ret_3m": ret_over(63),
        "ytd": float(p.iloc[-1] / p[p.index.year < p.index[-1].year].iloc[-1] - 1)
        if (p.index.year < p.index[-1].year).any() else np.nan,
        "ret_1y": ret_over(TRADING_DAYS),
        "ret_5y": ret_over(TRADING_DAYS * 5),
        "best_year": (yearly.idxmax().year, yearly.max()) if len(yearly) else None,
        "worst_year": (yearly.idxmin().year, yearly.min()) if len(yearly) else None,
        "pct_years_up": float((yearly > 0).mean()) if len(yearly) else np.nan,
        "pct_1y_windows_up": float((roll_1y > 0).mean()) if len(roll_1y) else np.nan,
        "ma200": ma200,
        "above_ma200": bool(p.iloc[-1] > ma200) if not np.isnan(ma200) else None,
        "vol_3m": daily.iloc[-63:].std() * np.sqrt(TRADING_DAYS),
    }


def simulate(prices: pd.Series, amount: float, months: int, n: int = 5000, block: int = 12,
             target_annual_mean: float = None, lookback_years: int = 40, seed: int = 7) -> np.ndarray:
    """Block-bootstrap Monte Carlo. Returns array (n, months+1) of portfolio values."""
    rets = monthly_returns(prices)
    rets = rets[rets.index >= rets.index[-1] - pd.DateOffset(years=lookback_years)].values
    if len(rets) < 24:
        return np.full((n, months + 1), np.nan)
    if target_annual_mean is not None:
        # shift arithmetic monthly mean so the geometric annual return roughly matches the target
        cur_geo = np.exp(np.mean(np.log1p(rets)) * 12) - 1
        shift = np.log1p(target_annual_mean) / 12 - np.log1p(cur_geo) / 12
        rets = np.expm1(np.log1p(rets) + shift)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(months / block))
    starts = rng.integers(0, len(rets) - block + 1, size=(n, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :months]
    path = np.cumprod(1 + rets[idx], axis=1)
    out = np.empty((n, months + 1))
    out[:, 0] = amount
    out[:, 1:] = amount * path
    return out


def simulate_joint(price_map: dict, amounts: dict, months: int, targets: dict = None, n: int = 5000,
                   block: int = 12, lookback_years: int = 40, min_common_years: int = 8, seed: int = 7):
    """Simulate several assets on the SAME resampled historical months, so their correlation is preserved
    (e.g., when stocks crash in a scenario, bonds/gold behave as they did in that same real month).

    Falls back to independent simulation when the shared history is too short. Returns
    (paths dict, joint: bool, common_start Timestamp|None).
    """
    targets = targets or {}
    rets = {k: monthly_returns(p) for k, p in price_map.items()}
    df = pd.DataFrame(rets).dropna()
    if len(df):
        df = df[df.index >= df.index[-1] - pd.DateOffset(years=lookback_years)]
    if len(price_map) > 1 and len(df) >= min_common_years * 12:
        arr = df.values.copy()
        for j, k in enumerate(df.columns):
            t = targets.get(k)
            if t is not None:
                cur_geo = np.exp(np.mean(np.log1p(arr[:, j])) * 12) - 1
                arr[:, j] = np.expm1(np.log1p(arr[:, j]) + np.log1p(t) / 12 - np.log1p(cur_geo) / 12)
        rng = np.random.default_rng(seed)
        n_blocks = int(np.ceil(months / block))
        starts = rng.integers(0, len(arr) - block + 1, size=(n, n_blocks))
        idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :months]
        paths = {}
        for j, k in enumerate(df.columns):
            growth = np.cumprod(1 + arr[idx, j], axis=1)
            out = np.empty((n, months + 1))
            out[:, 0] = amounts[k]
            out[:, 1:] = amounts[k] * growth
            paths[k] = out
        return paths, True, df.index[0]
    paths = {k: simulate(p, amounts[k], months, n=n, block=block, target_annual_mean=targets.get(k),
                         lookback_years=lookback_years, seed=seed + i)
             for i, (k, p) in enumerate(price_map.items())}
    return paths, False, None


def fixed_rate_paths(amount: float, apy: float, months: int, n: int = 1) -> np.ndarray:
    t = np.arange(months + 1) / 12
    return np.tile(amount * (1 + apy) ** t, (n, 1))


def summarize_paths(paths: np.ndarray, amount: float) -> dict:
    end = paths[:, -1]
    pct = np.nanpercentile(end, [5, 25, 50, 75, 95])
    worst_path_dd = np.nanmin(paths / np.maximum.accumulate(paths, axis=1) - 1, axis=1)
    return {
        "p5": pct[0], "p25": pct[1], "p50": pct[2], "p75": pct[3], "p95": pct[4],
        "mean": float(np.nanmean(end)),
        "prob_loss": float(np.nanmean(end < amount)),
        "prob_double": float(np.nanmean(end >= 2 * amount)),
        "median_worst_dip": float(np.nanmedian(worst_path_dd)),
        "bad_case_dip": float(np.nanpercentile(worst_path_dd, 10)),
    }


def band(paths: np.ndarray) -> pd.DataFrame:
    q = np.nanpercentile(paths, [5, 25, 50, 75, 95], axis=0)
    return pd.DataFrame(q.T, columns=["p5", "p25", "p50", "p75", "p95"])


def forward_estimate(asset_class: str, info: dict, macro: dict) -> tuple:
    """A forward-looking annual return estimate and an explanation of where it came from.

    Returns (estimate or None, explanation). These are textbook rules of thumb, not forecasts.
    """
    infl = macro.get("inflation_yoy", 2.5)
    infl = 2.5 if infl is None or np.isnan(infl) else infl
    if asset_class in ("Bond fund", "Treasury / cash-like fund"):
        # Yahoo: 'yield' is a fraction, 'dividendYield' is in percent
        y = info.get("yield") or ((info.get("dividendYield") or 0) / 100)
        if y:
            return y, (f"For bonds, today's yield ({y:.1%}) has historically been the single best predictor of the "
                       f"fund's return over roughly its duration. Price swings from rate changes average out.")
        t = macro.get("t3m" if asset_class.startswith("Treasury") else "t10", np.nan)
        if not np.isnan(t):
            return t / 100, f"Using the current Treasury yield ({t:.2f}%) as a proxy for the fund's yield."
    if asset_class in ("Broad index fund", "International fund"):
        pe = info.get("trailingPE") or info.get("forwardPE")
        if pe and pe > 0:
            ey = 1 / pe
            est = ey + infl / 100
            return est, (f"Earnings-yield model: 1/P-E = {ey:.1%} (the 'real' return if valuations stay put) plus "
                         f"~{infl:.1f}% inflation ≈ {est:.1%}/yr. A high P/E means a low starting yield - "
                         f"historically a sign of lower future 10-yr returns, though a poor short-term timing tool.")
    return None, ("No reliable forward anchor for this type of asset (single stocks, crypto, gold, sector bets), "
                  "so the forward-anchored view falls back to its own history.")

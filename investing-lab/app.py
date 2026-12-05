"""Investing Lab - an educational dashboard for learning how investments behave.

Run:  .venv/bin/streamlit run app.py
"""
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analytics as an
import commentary as cm
import data
import news
from universe import (ASSET_CLASSES, ASSETS, FIXED_PRODUCTS, INDEXES, RISK_LABELS, all_options, class_of,
                      name_of)

import theme

st.set_page_config(page_title="Investing Lab", page_icon="📈", layout="wide")
theme.setup()

COLORS = ["#2E7D4F", "#5B7083", "#C8872E", "#8E5EA7"]  # green, slate-silver, amber, plum
UP, DOWN = "#1a9e55", "#d1453b"

# ------------------------------------------------------------------ sidebar
st.sidebar.title("📈 Investing Lab")
st.sidebar.caption("Learn how investments behave. Education, not advice.")
with st.sidebar:
    theme.toggle()
PAGES = ["Market pulse", "Explore an option", "Compare options", "News & context", "Learn the basics"]
_qp = st.query_params.get("page")
page = st.sidebar.radio("Go to", PAGES, index=PAGES.index(_qp) if _qp in PAGES else 0,
                        label_visibility="collapsed")
st.query_params["page"] = page  # remembered in the URL so a theme switch reload stays on this page

st.sidebar.divider()
st.sidebar.subheader("AI commentary (optional)")
_secret_key = None
try:
    _secret_key = st.secrets.get("ANTHROPIC_API_KEY")
except Exception:
    pass
api_key = _secret_key or os.environ.get("ANTHROPIC_API_KEY") or st.sidebar.text_input(
    "Anthropic API key", type="password",
    help="Adds Claude-written explanations of news and comparisons. Without it, the built-in "
         "commentary still works. Get a key at console.anthropic.com.")
client = cm.get_client(api_key)
st.sidebar.caption("✅ AI commentary on" if client else "Built-in commentary only")

st.sidebar.divider()
st.sidebar.caption("Data: Yahoo Finance (quotes may be delayed up to 15 min), FRED (St. Louis Fed), "
                   "Google News. Projections are simulations of history - not predictions.")


# ------------------------------------------------------------------ helpers
def md(text):
    """st.markdown treats paired $ signs as LaTeX math; escape them."""
    st.markdown(text.replace("$", "\\$"))


def fmt_money(x):
    return "n/a" if x is None or np.isnan(x) else f"${x:,.0f}"


def risk_badge(r):
    return f"{'●' * r}{'○' * (5 - r)}  {RISK_LABELS[r]} risk"


def ai_button(label, prompt, key):
    if not client:
        st.caption("💡 Add an Anthropic API key in the sidebar for an AI-written explanation here.")
        return
    if st.button(label, key=key):
        with st.spinner("Claude is reading the data..."):
            st.session_state[key + "_out"] = cm.ai_write(client, prompt)
    if st.session_state.get(key + "_out"):
        with st.container(border=True):
            md(st.session_state[key + "_out"])


def show_headlines(items, show_tags=True, max_items=12):
    if not items:
        st.info("No headlines found right now.")
        return
    for it in items[:max_items]:
        t = news.tag(it["title"])
        meta = " · ".join(x for x in [it.get("source"), news.ago(it.get("time"))] if x)
        st.markdown(f"**[{it['title']}]({it['link']})**  \n<small>{meta}</small>", unsafe_allow_html=True)
        if show_tags and (t["themes"] or t["tickers"]):
            bits = []
            if t["themes"]:
                bits.append("Themes: " + ", ".join(n for n, _ in t["themes"]))
            if t["tickers"]:
                bits.append("Often moves: " + ", ".join(t["tickers"]))
            with st.expander(" · ".join(bits), expanded=False):
                for n, why in t["themes"]:
                    st.markdown(f"- **{n}:** {why}")


def class_explainer(cls_name, expanded=True):
    c = ASSET_CLASSES[cls_name]
    st.markdown(f"**{cls_name}** · {risk_badge(c['risk'])}")
    st.write(c["what"])
    st.markdown(f"**How you make money:** {c['how_you_make_money']}")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**✅ Pros**")
        for p in c["pros"]:
            st.markdown(f"- {p}")
    with col2:
        st.markdown("**⚠️ Cons**")
        for p in c["cons"]:
            st.markdown(f"- {p}")
    st.markdown("**What drives the price:** " + "; ".join(c["drivers"]) + ".")
    st.markdown(f"**📈 Tends to rise when:** {c['rises_when']}")
    st.markdown(f"**📉 Tends to fall when:** {c['falls_when']}")
    st.markdown(f"**Typically used for:** {c['best_for']}")


def fixed_default_rate(key):
    _, _, series, spread, _ = FIXED_PRODUCTS[key]
    y = data.latest(data.fred(series))
    return max(0.0, (y + spread)) if not np.isnan(y) else 3.5


def price_chart(prices: pd.Series, title=""):
    fig = go.Figure(go.Scatter(x=prices.index, y=prices.values, mode="lines", line=dict(color=COLORS[0], width=2)))
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10), title=title, hovermode="x unified",
                      yaxis_title="Price (dividends reinvested)")
    return fig


# ================================================================== PAGES
def page_market():
    st.title("Market pulse")
    st.caption("What markets are doing today, and the economic numbers behind it. Quotes refresh every minute.")

    @st.fragment(run_every="60s")
    def live_tiles():
        q = data.quotes(tuple(INDEXES))
        cols = st.columns(5)
        for i, (t, label) in enumerate(INDEXES.items()):
            r = q.loc[t] if t in q.index else None
            with cols[i % 5]:
                if r is None or np.isnan(r["price"]):
                    st.metric(label, "n/a")
                    continue
                if t == "^TNX":
                    val = f"{r['price']:.2f}%"
                    delta = f"{(r['price'] - r['prev']) * 100:+.0f} bp"
                else:
                    val = f"{r['price']:,.2f}"
                    delta = f"{r['change'] * 100:+.2f}%"
                inverse = t in ("^VIX", "^TNX")
                st.metric(label, val, delta, delta_color="inverse" if inverse else "normal")
        st.caption(f"Updated {pd.Timestamp.now():%I:%M:%S %p}. VIX and yields shown inverse-colored: rising = "
                   f"more fear / tighter money.")
        intr = data.intraday("^GSPC")
        if len(intr):
            fig = go.Figure(go.Scatter(x=intr.index, y=intr.values, mode="lines",
                                       line=dict(color=UP if intr.iloc[-1] >= intr.iloc[0] else DOWN)))
            fig.update_layout(height=220, margin=dict(l=10, r=10, t=30, b=10), title="S&P 500 today (5-min)")
            st.plotly_chart(fig, use_container_width=True)

    live_tiles()

    st.subheader("The economy in 6 numbers")
    m = data.macro_snapshot()
    c = st.columns(6)
    c[0].metric("Fed funds rate", f"{m['fed_funds']:.2f}%", f"{m['fed_funds'] - m['fed_funds_6m_ago']:+.2f} vs 6mo",
                delta_color="off")
    c[1].metric("Inflation (CPI y/y)", f"{m['inflation_yoy']:.1f}%", help=f"As of {m['cpi_date']}. Fed target: 2%.")
    c[2].metric("Unemployment", f"{m['unemployment']:.1f}%")
    c[3].metric("3-mo T-bill", f"{m['t3m']:.2f}%", help="What 'risk-free' cash earns. The bar every investment must beat.")
    c[4].metric("10-yr Treasury", f"{m['t10']:.2f}%", f"{m['t10'] - m['t10_3m_ago']:+.2f} vs 3mo", delta_color="inverse")
    c[5].metric("Yield curve (10y-2y)", f"{m['curve_2s10s']:+.2f}",
                help="Negative ('inverted') has preceded most US recessions, with long and variable lags.")

    with st.expander("📖 What these numbers mean right now", expanded=True):
        real_cash = m["t3m"] - m["inflation_yoy"]
        st.markdown(f"""
- **Fed funds ({m['fed_funds']:.2f}%)** is the Fed's main lever. It sets what cash, CDs and savings pay, and it's the
  'gravity' on every other asset: when it falls, future profits are worth more today, which lifts stock and bond prices.
  It is {'lower' if m['fed_funds'] < m['fed_funds_6m_ago'] else 'higher' if m['fed_funds'] > m['fed_funds_6m_ago'] else 'unchanged'}
  than 6 months ago.
- **Inflation ({m['inflation_yoy']:.1f}%)** vs. the Fed's 2% target. {'Above target keeps the Fed cautious about cutting.' if m['inflation_yoy'] > 2.5 else 'Near target gives the Fed room to ease.'}
- **Real cash yield ≈ {real_cash:+.1f}%** (T-bill minus inflation). {'Positive: cash is actually growing your purchasing power.' if real_cash > 0 else 'Negative: cash is losing purchasing power.'}
- **10-yr yield ({m['t10']:.2f}%)** drives mortgage rates and is the yardstick for stock valuations. Rising
  yields are a headwind for bonds, REITs and high-P/E growth stocks.
- **Yield curve ({m['curve_2s10s']:+.2f})**: {'inverted - markets expect rate cuts / slower growth ahead.' if m['curve_2s10s'] < 0 else 'positively sloped - the normal shape.'}
""")

    st.subheader("Top market headlines")
    items = news.google_news(news.TOPICS["Markets today"], limit=10, days=1)
    show_headlines(items, max_items=8)
    ai_button("🧠 Explain today's market in plain English",
              f"Today's macro data: {cm.macro_block(m)}\n\nToday's market headlines:\n{cm.headlines_block(items)}\n\n"
              "Write a 'today in markets' briefing for a learning investor: what's driving markets, why, which "
              "asset types are affected and how, and one concept worth learning from today's news.",
              key="ai_market")


def page_explore():
    st.title("Explore an option")
    opts = all_options()
    labels = [lbl for _, lbl in opts]
    c1, c2 = st.columns([3, 2])
    choice = c1.selectbox("Pick an investment", labels, index=0)
    custom = c2.text_input("…or type any ticker (e.g. PLTR, VTSAX, ARM)").strip().upper()
    key = custom or opts[labels.index(choice)][0]
    cls = class_of(key)

    if key in FIXED_PRODUCTS:
        return explore_fixed(key)

    with st.spinner("Loading price history..."):
        prices = data.history(key)
    if prices.empty:
        st.error(f"Couldn't load data for {key}. Check the ticker symbol.")
        return
    inf = data.info(key)
    nm = name_of(key) if key in ASSETS else inf.get("longName") or inf.get("shortName") or key
    if key not in ASSETS:
        qt = (inf.get("quoteType") or "").upper()
        cls = {"ETF": "Broad index fund", "MUTUALFUND": "Broad index fund",
               "CRYPTOCURRENCY": "Crypto"}.get(qt, "Individual stock")

    q = data.quotes((key,))
    last = q.loc[key, "price"] if key in q.index else prices.iloc[-1]
    chg = q.loc[key, "change"] if key in q.index else np.nan
    st.header(f"{nm} ({key})")
    m1, m2, m3 = st.columns([2, 2, 3])
    m1.metric("Price", f"${last:,.2f}", f"{chg * 100:+.2f}% today" if not np.isnan(chg) else None)
    m2.markdown(f"**Type:** {cls}  \n**Risk:** {risk_badge(ASSET_CLASSES[cls]['risk'])}")
    note = ASSETS[key][2] if key in ASSETS else (inf.get("longBusinessSummary", "")[:300] + "…"
                                                  if inf.get("longBusinessSummary") else "")
    m3.markdown(note)

    tab_over, tab_learn, tab_proj, tab_news = st.tabs(["Overview & commentary", "What is this?",
                                                       "Projection", "News"])
    s = an.stats(prices)
    macro = data.macro_snapshot()
    with tab_over:
        period = st.radio("Chart period", ["1M", "6M", "YTD", "1Y", "5Y", "10Y", "Max"], index=4, horizontal=True)
        end = prices.index[-1]
        start = {"1M": end - pd.DateOffset(months=1), "6M": end - pd.DateOffset(months=6),
                 "YTD": pd.Timestamp(end.year, 1, 1), "1Y": end - pd.DateOffset(years=1),
                 "5Y": end - pd.DateOffset(years=5), "10Y": end - pd.DateOffset(years=10),
                 "Max": prices.index[0]}[period]
        view = prices[prices.index >= start]
        ret = view.iloc[-1] / view.iloc[0] - 1
        st.plotly_chart(price_chart(view, f"{period}: {ret * 100:+.1f}%"), use_container_width=True)

        k = st.columns(6)
        k[0].metric("Avg yearly return", cm.pct_plain(s["cagr"]), help=f"Compound annual growth since {s['start']:%Y}")
        k[1].metric("Volatility", cm.pct_plain(s["vol"], 0), help="Annualized std. dev. of daily returns")
        k[2].metric("Worst drop", cm.pct(s["max_dd"], 0))
        k[3].metric("From high", cm.pct(s["current_dd"], 0))
        k[4].metric("1-year", cm.pct(s["ret_1y"]))
        k[5].metric("Years up", cm.pct_plain(s["pct_years_up"], 0))

        st.subheader("Commentary")
        for line in cm.asset_commentary(nm, cls, s, inf, macro):
            md(f"- {line}")
        items = news.ticker_news(key, limit=8)
        ai_button(f"🧠 Deep-dive: what's going on with {key}?",
                  f"Asset: {nm} ({key}), type: {cls}.\nStats: avg yearly return {cm.pct_plain(s['cagr'])}, "
                  f"volatility {cm.pct_plain(s['vol'])}, worst drop {cm.pct(s['max_dd'])}, currently "
                  f"{cm.pct(s['current_dd'])} from high, 1-month {cm.pct(s['ret_1m'])}, YTD {cm.pct(s['ytd'])}, "
                  f"1-yr {cm.pct(s['ret_1y'])}, trailing P/E {inf.get('trailingPE')}, forward P/E "
                  f"{inf.get('forwardPE')}.\nMacro: {cm.macro_block(macro)}\nRecent headlines:\n"
                  f"{cm.headlines_block(items)}\n\nExplain what's driving this asset lately, the bull and bear "
                  "cases investors are debating, the key risks, and what upcoming events or data would matter most.",
                  key=f"ai_explore_{key}")

    with tab_learn:
        class_explainer(cls)
        if key not in ASSETS and inf.get("longBusinessSummary"):
            st.markdown("**About the company/fund**")
            st.write(inf["longBusinessSummary"])

    with tab_proj:
        projection_single(key, nm, cls, prices, inf, macro)

    with tab_news:
        show_headlines(news.ticker_news(key, limit=12))


def projection_single(key, nm, cls, prices, inf, macro):
    c1, c2, c3 = st.columns(3)
    amount = c1.number_input("Amount ($)", 100, 10_000_000, 1000, step=100, key=f"amt_{key}")
    years = c2.slider("Years", 1, 30, 10, key=f"yrs_{key}")
    method = c3.radio("Method", ["Historical", "Forward-anchored"], key=f"m_{key}", horizontal=True)
    target, why = (None, "")
    if method == "Forward-anchored":
        target, why = an.forward_estimate(cls, inf, macro)
        st.caption(why)
    sim_prices, splice_note = data.sim_history(key)
    if splice_note:
        st.caption(splice_note)
    paths = an.simulate(sim_prices, amount, years * 12, target_annual_mean=target)
    if np.isnan(paths).all():
        st.warning("Not enough history (need 2+ years) to simulate this one.")
        return
    summ = an.summarize_paths(paths, amount)
    fan_chart({nm: paths}, years)
    r = st.columns(5)
    r[0].metric("Bad case (5%)", fmt_money(summ["p5"]))
    r[1].metric("Below average (25%)", fmt_money(summ["p25"]))
    r[2].metric("Middle (median)", fmt_money(summ["p50"]))
    r[3].metric("Above average (75%)", fmt_money(summ["p75"]))
    r[4].metric("Good case (95%)", fmt_money(summ["p95"]))
    md(f"- **{cm.pct_plain(summ['prob_loss'], 0)}** of simulations ended below your ${amount:,.0f}; "
                f"**{cm.pct_plain(summ['prob_double'], 0)}** at least doubled it.\n"
                f"- In the median scenario you'd still sit through a **{cm.pct(summ['median_worst_dip'], 0)}** "
                f"dip at some point; in a bad 1-in-10 scenario, **{cm.pct(summ['bad_case_dip'], 0)}**.")
    method_note()


def fan_chart(path_map: dict, years: int, infl: float = 0.0):
    fig = go.Figure()
    for i, (nm, paths) in enumerate(path_map.items()):
        b = an.band(paths)
        x = np.arange(len(b)) / 12
        if infl:
            b = b.div((1 + infl) ** x, axis=0)
        col = COLORS[i % len(COLORS)]
        rgba = f"rgba({int(col[1:3], 16)},{int(col[3:5], 16)},{int(col[5:7], 16)},"
        fig.add_trace(go.Scatter(x=np.r_[x, x[::-1]], y=np.r_[b["p95"], b["p5"][::-1]], fill="toself",
                                 fillcolor=rgba + "0.10)", line=dict(width=0), hoverinfo="skip",
                                 name=f"{nm} 5-95%", showlegend=False))
        fig.add_trace(go.Scatter(x=np.r_[x, x[::-1]], y=np.r_[b["p75"], b["p25"][::-1]], fill="toself",
                                 fillcolor=rgba + "0.22)", line=dict(width=0), hoverinfo="skip",
                                 name=f"{nm} 25-75%", showlegend=False))
        fig.add_trace(go.Scatter(x=x, y=b["p50"], line=dict(color=col, width=3), name=f"{nm} (median)"))
    fig.update_layout(height=400, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      xaxis_title="Years from now", yaxis_title="Value ($)" + (" in today's dollars" if infl else ""),
                      yaxis_tickprefix="$", legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Line = median outcome. Dark band = middle 50% of outcomes. Light band = 90% of outcomes.")


def method_note():
    with st.expander("How these projections work (and their limits)"):
        st.markdown("""
- **Historical:** 5,000 simulated futures built by stitching together random real 12-month stretches of this
  asset's own monthly returns (block bootstrap, up to the last 40 years). Crashes, rallies and their
  clustering are kept; nothing is assumed to be normally distributed. Newer ETFs are extended back with an
  older fund tracking the same market (e.g., VOO with VFINX since 1980) so 1987, 2000-02 and 2008 are included.
- **Forward-anchored:** the same shapes and volatility, but the average is reset to what today's prices imply -
  current yield for bonds and cash, earnings yield + inflation for broad stock funds. Useful when the past
  was unusually good or bad (e.g., the 40-year bond bull market that ended in 2020).
- **Limits:** the future can contain events not in the sample; short histories (new funds, crypto)
  give unstable estimates; taxes and fees beyond the fund's own aren't included. Treat the bands as
  *"what would happen if the future rhymed with the past"*, not as a forecast.
""")


def explore_fixed(key):
    nm, cls, _, _, term = FIXED_PRODUCTS[key]
    st.header(nm)
    default = fixed_default_rate(key)
    c1, c2, c3 = st.columns(3)
    apy = c1.number_input("APY you're offered (%)", 0.0, 15.0, round(default, 2), 0.05,
                          help="Default is estimated from the matching Treasury yield. Check bank sites for real offers.")
    amount = c2.number_input("Amount ($)", 100, 10_000_000, 1000, step=100)
    years = c3.slider("Years", 1, 30, int(term) if term else 5)
    st.markdown(f"**Type:** {cls} · {risk_badge(ASSET_CLASSES[cls]['risk'])}")
    m = data.macro_snapshot()
    end = amount * (1 + apy / 100) ** years
    real = end / (1 + m["inflation_yoy"] / 100) ** years
    r = st.columns(3)
    r[0].metric(f"Balance after {years} yrs", fmt_money(end), f"+{fmt_money(end - amount)} interest")
    r[1].metric("In today's dollars", fmt_money(real), help=f"Assuming inflation stays at {m['inflation_yoy']:.1f}%")
    r[2].metric("Real yield", f"{apy - m['inflation_yoy']:+.2f}%/yr")
    md(f"- **Guaranteed** (up to FDIC limits) - this is the one option on the dashboard with no range of "
                f"outcomes{' for the CD term' if term else ''}.\n"
                + (f"- If you roll it over after {term:.0f} yr(s), the new rate depends on where rates are then. "
                   f"The Fed funds rate is {m['fed_funds']:.2f}% today.\n" if term else
                   "- The rate floats: if the Fed cuts, this rate usually drops within weeks.\n")
                + f"- **Real return:** {apy:.2f}% APY minus {m['inflation_yoy']:.1f}% inflation ≈ "
                  f"{apy - m['inflation_yoy']:+.2f}%/yr of actual purchasing power.")
    st.divider()
    class_explainer(cls)


def page_compare():
    st.title("Compare options side by side")
    st.caption("Put money into different options today and see the range of what each could become.")
    opts = all_options()
    labels = [lbl for _, lbl in opts]
    lbl_to_key = {lbl: k for k, lbl in opts}
    default = [l for l in labels if l.startswith(("VOO ", "BND "))] + ["1-Year CD"]
    picks = st.multiselect("Choose 2-4 options", labels, default=default, max_selections=4)
    extra = st.text_input("Add any other ticker (optional)").strip().upper()
    keys = [lbl_to_key[l] for l in picks] + ([extra] if extra else [])
    keys = keys[:4]
    if len(keys) < 2:
        st.info("Pick at least two options.")
        return

    c1, c2, c3 = st.columns(3)
    years = c1.slider("Time horizon (years)", 1, 30, 5)
    method = c2.radio("Projection method", ["Historical", "Forward-anchored"], horizontal=True)
    real = c3.toggle("Show in today's dollars (inflation-adjusted)", value=False)
    macro = data.macro_snapshot()
    infl = macro["inflation_yoy"] / 100 if real else 0.0

    st.markdown("**How much into each?**")
    acols = st.columns(len(keys))
    amounts, apys = {}, {}
    for i, k in enumerate(keys):
        amounts[k] = acols[i].number_input(name_of(k), 100, 10_000_000, 1000, step=100, key=f"cmp_amt_{k}")
        if k in FIXED_PRODUCTS:
            apys[k] = acols[i].number_input("APY %", 0.0, 15.0, round(fixed_default_rate(k), 2), 0.05,
                                            key=f"cmp_apy_{k}") / 100

    months = years * 12
    market_keys = [k for k in keys if k not in FIXED_PRODUCTS]
    price_map, targets, notes = {}, {}, []
    with st.spinner("Running 5,000 simulations..."):
        for k in market_keys:
            p, splice_note = data.sim_history(k)
            if p.empty:
                st.error(f"No data for {k}.")
                return
            price_map[k] = p
            if splice_note:
                notes.append(splice_note)
            if method == "Forward-anchored":
                t, why = an.forward_estimate(class_of(k), data.info(k), macro)
                targets[k] = t
                notes.append(f"**{k}:** {why}")
        paths, joint, common_start = an.simulate_joint(price_map, {k: amounts[k] for k in market_keys}, months,
                                                       targets) if market_keys else ({}, False, None)
        n = next(iter(paths.values())).shape[0] if paths else 5000
        for k in keys:
            if k in FIXED_PRODUCTS:
                paths[k] = an.fixed_rate_paths(amounts[k], apys[k], months, n)
    ordered = {name_of(k): paths[k] for k in keys}
    fan_chart(ordered, years, infl)
    if notes:
        with st.expander("Data and assumptions used"):
            for nt in notes:
                md(f"- {nt}")
    if len(market_keys) > 1:
        st.caption(f"Assets simulated **together** on the same historical months since {common_start:%Y}, so their "
                   f"real-world correlation is kept." if joint else
                   "Shared history is short (one asset is new), so assets were simulated independently - "
                   "correlation between them is not captured.")

    disc = (lambda v: v / (1 + infl) ** years) if real else (lambda v: v)
    summs = {k: an.summarize_paths(paths[k], amounts[k]) for k in keys}
    table = pd.DataFrame({
        name_of(k): {
            "Invested": fmt_money(amounts[k]),
            "Bad case (5th pct)": fmt_money(disc(summs[k]["p5"])),
            "Median": fmt_money(disc(summs[k]["p50"])),
            "Good case (95th pct)": fmt_money(disc(summs[k]["p95"])),
            "Chance of losing money": cm.pct_plain(summs[k]["prob_loss"], 0),
            "Chance of doubling": cm.pct_plain(summs[k]["prob_double"], 0),
            "Typical worst dip on the way": cm.pct(summs[k]["median_worst_dip"], 0),
            "Risk level": RISK_LABELS[ASSET_CLASSES[class_of(k)]["risk"]],
        } for k in keys})
    st.dataframe(table, use_container_width=True)

    # ending-value distributions
    fig = go.Figure()
    for i, k in enumerate(keys):
        end = disc(paths[k][:, -1])
        if np.nanstd(end) < 1e-6:
            fig.add_vline(x=float(end[0]), line=dict(color=COLORS[i], width=3, dash="dash"),
                          annotation_text=name_of(k))
        else:
            fig.add_trace(go.Histogram(x=end, name=name_of(k), opacity=0.55, marker_color=COLORS[i], nbinsx=80,
                                       histnorm="probability"))
    fig.update_layout(barmode="overlay", height=320, margin=dict(l=10, r=10, t=30, b=10),
                      title=f"Where you might end up after {years} years", xaxis_tickprefix="$",
                      yaxis_title="Share of simulations", legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)

    a, b = keys[0], keys[1]
    win = float(np.mean(paths[a][:, -1] - amounts[a] > paths[b][:, -1] - amounts[b]))
    st.subheader("Commentary")
    for line in cm.compare_commentary(name_of(a), name_of(b), summs[a], summs[b], amounts[a], years, win):
        md(f"- {line}")

    st.subheader("Reality check: what actually happened in the past")
    lookback = st.select_slider("If you had invested this much…", [1, 3, 5, 10, 15, 20], value=min(years, 10),
                                format_func=lambda y: f"{y} years ago")
    fig2 = go.Figure()
    start = pd.Timestamp.now() - pd.DateOffset(years=lookback)
    rows = []
    for i, k in enumerate(keys):
        if k in FIXED_PRODUCTS:
            idx = pd.date_range(start, pd.Timestamp.now(), freq="ME")
            t = np.arange(len(idx)) / 12
            ser = pd.Series(amounts[k] * (1 + apys[k]) ** t, index=idx)
            lbl = f"{name_of(k)} (at today's rate)"
        else:
            p = price_map[k]
            p = p[p.index >= start]
            if p.empty or p.index[0] > start + pd.DateOffset(months=2):
                rows.append(f"{k}: not enough history for {lookback} years.")
                continue
            ser = amounts[k] * p / p.iloc[0]
            lbl = name_of(k)
        fig2.add_trace(go.Scatter(x=ser.index, y=ser.values, name=lbl, line=dict(color=COLORS[i], width=2)))
        rows.append(f"**{lbl}:** {fmt_money(amounts[k])} → **{fmt_money(ser.iloc[-1])}**, lowest point "
                    f"{fmt_money(ser.min())}")
    fig2.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                       yaxis_tickprefix="$", legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig2, use_container_width=True)
    for r in rows:
        md(f"- {r}")
    st.caption("One real path out of many possible ones - a useful gut-check on the simulations, not a guide to "
               "the future.")

    prompt = (f"The reader is comparing putting money into these options for {years} years:\n" +
              "\n".join(f"- {name_of(k)} ({class_of(k)}): ${amounts[k]:,.0f}; simulated median "
                        f"${summs[k]['p50']:,.0f}, 5th pct ${summs[k]['p5']:,.0f}, 95th pct ${summs[k]['p95']:,.0f}, "
                        f"P(loss) {summs[k]['prob_loss']:.0%}, typical worst dip {summs[k]['median_worst_dip']:.0%}"
                        for k in keys) +
              f"\nMacro: {cm.macro_block(macro)}\n\nExplain the trade-offs between these options for this horizon, "
              "what kind of situation or goal each tends to suit, how current conditions (rates, inflation, "
              "valuations) affect each, and common beginner mistakes with this kind of choice. Also mention "
              "that combining them is an option and what that does to risk.")
    method_note()
    ai_button("🧠 Explain this comparison", prompt, key="ai_cmp_" + "_".join(keys) + f"_{years}")


def page_news():
    st.title("News & context")
    st.caption("Headlines tagged with the themes they touch and the parts of the market those themes usually move.")
    c1, c2 = st.columns([2, 3])
    topic = c1.selectbox("Topic", list(news.TOPICS))
    search = c2.text_input("…or search anything (e.g. 'Anthropic IPO', 'Nvidia CEO', 'Fed meeting')").strip()
    days = st.radio("Window", [1, 3, 7], index=1, horizontal=True, format_func=lambda d: f"Last {d} day(s)")
    query = search or news.TOPICS[topic]
    items = news.google_news(query, limit=20, days=days)

    left, right = st.columns([3, 2])
    with left:
        st.subheader(f"Headlines: {search or topic}")
        show_headlines(items, max_items=20)
    with right:
        st.subheader("Why it matters")
        counts = {}
        for it in items:
            for n, why in news.tag(it["title"])["themes"]:
                counts.setdefault(n, [0, why])[0] += 1
        if counts:
            for n, (cnt, why) in sorted(counts.items(), key=lambda x: -x[1][0]):
                with st.container(border=True):
                    st.markdown(f"**{n}** · {cnt} headline{'s' if cnt > 1 else ''}")
                    st.caption(why)
        else:
            st.caption("No recognized market themes in these headlines.")
        macro = data.macro_snapshot()
        ai_button("🧠 Explain these headlines and their market implications",
                  f"Search/topic: {query}\nMacro: {cm.macro_block(macro)}\nHeadlines:\n{cm.headlines_block(items)}\n\n"
                  "Explain the story (or stories) here: what happened, why markets care, which companies/sectors/"
                  "asset types are likely affected and in which direction, the optimistic and pessimistic "
                  "readings, and what to watch next. If the headlines conflict or are speculative, say so.",
                  key=f"ai_news_{query}_{days}")


GLOSSARY = {
    "Stock / share": "A slice of ownership in a company.",
    "ETF": "Exchange-traded fund: a basket of investments that trades like a single stock.",
    "Index": "A list of companies used to measure a market (S&P 500 = 500 big US companies). You can't buy an index "
             "directly - you buy a fund that copies it.",
    "Mutual fund": "Like an ETF but priced once a day; some are actively managed and charge more.",
    "Expense ratio": "Yearly fee a fund charges, as a % of your money. 0.03% = $3/yr per $10,000.",
    "Dividend": "Cash a company pays shareholders from profits.",
    "Yield": "Income as a % of price. For bonds, the yield is the best estimate of the return if held to maturity.",
    "P/E ratio": "Price ÷ yearly earnings per share. How many dollars investors pay for $1 of profit.",
    "Earnings yield": "1 ÷ P/E. A rough 'real return' a stock market offers if valuations don't change.",
    "Market cap": "Share price × shares outstanding = what the whole company is worth to the market.",
    "Volatility": "How much a price swings, measured as the annualized standard deviation of returns.",
    "Drawdown": "Drop from a previous high. 'Max drawdown' is the worst such drop.",
    "Bull / bear market": "Rising market / a fall of 20%+ from the high. A 10-20% fall is a 'correction'.",
    "Duration": "A bond's sensitivity to rates: a duration of 6 means ~6% price drop per 1-point rise in rates.",
    "Basis point (bp)": "0.01%. A rate going from 4.00% to 4.25% is +25 bp.",
    "Fed funds rate": "The overnight rate the Federal Reserve targets; the base for all other US rates.",
    "Yield curve": "Yields across maturities. 'Inverted' (short > long) has historically preceded recessions.",
    "CPI": "Consumer Price Index - the main inflation measure.",
    "APY": "Annual percentage yield, including compounding. Compare savings/CD offers on APY.",
    "FDIC insurance": "US government guarantee on bank deposits, up to $250k per depositor per bank per category.",
    "Diversification": "Owning many things that don't all fall at once - the only 'free lunch' in investing.",
    "Dollar-cost averaging": "Investing a fixed amount on a schedule regardless of price - removes timing decisions.",
    "Rebalancing": "Periodically selling what's grown and buying what's lagged to restore your target mix.",
    "Asset allocation": "Your split between stocks, bonds, cash, etc. It explains most of a portfolio's behavior.",
    "Correlation": "How much two assets move together (-1 to +1). Low correlation is what makes diversification work.",
    "Real return": "Return after inflation - what actually happened to your purchasing power.",
    "Capital gains": "Profit when you sell for more than you paid. Held > 1 year = lower long-term tax rate.",
    "401(k) / IRA / Roth": "Tax-advantaged accounts. Traditional = tax break now, taxed later; Roth = taxed now, "
                           "tax-free later. Employer 401(k) matches are free money.",
    "IPO": "Initial public offering - when a private company first sells shares on the stock market.",
    "Short selling": "Betting a price will fall by borrowing and selling shares. Losses are theoretically unlimited.",
    "Options": "Contracts giving the right to buy/sell at a set price. Leveraged and complex - not beginner tools.",
}


def page_learn():
    st.title("Learn the basics")
    t1, t2, t3 = st.tabs(["Asset types side by side", "Key ideas", "Glossary"])
    with t1:
        rows = [{"Type": k, "Risk": RISK_LABELS[v["risk"]], "Make money from": v["how_you_make_money"],
                 "Typically for": v["best_for"]} for k, v in sorted(ASSET_CLASSES.items(), key=lambda x: x[1]["risk"])]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        pick = st.selectbox("Read more about", list(ASSET_CLASSES))
        class_explainer(pick)
    with t2:
        st.markdown("""
#### 1. Risk and return come as a package
Higher expected return almost always means a wider range of outcomes, including bigger temporary losses.
Use **Compare options** to see this: stocks have higher medians *and* wider bands than CDs.

#### 2. Time horizon decides what risk you can take
Money needed in under ~2 years generally sits in cash-like options: there's no time to recover from a crash.
Over 10+ years, diversified stock funds have historically ended higher in the large majority of periods.

#### 3. Diversification
A single stock can go to zero; the whole market essentially can't. Owning many uncorrelated things reduces
risk without proportionally reducing return.

#### 4. Fees and taxes compound too
A 1% yearly fee costs ~25% of your ending balance over 30 years. Tax-advantaged accounts (401(k), IRA, Roth IRA)
are often worth more than any investment pick.

#### 5. Prices move on *surprises*
Markets price in what's expected. Good news that was expected can still drop a stock; that's why the commentary
here talks about "vs. expectations".

#### 6. The usual order of operations
Many personal-finance guides suggest roughly: (1) emergency fund in savings, (2) capture any employer 401(k) match,
(3) pay off high-interest debt, (4) invest for long-term goals in diversified, low-cost funds, (5) only then
consider individual stocks or speculative assets with money you can afford to lose. Your situation may differ -
for big decisions, a fee-only fiduciary advisor is worth a conversation.

#### 7. Behavior beats brilliance
The biggest losses for individual investors come from selling in a panic and buying in euphoria. The
"worst dip along the way" numbers on this dashboard are there so you know what you're signing up for in advance.
""")
    with t3:
        q = st.text_input("Search the glossary").lower()
        for term, d in GLOSSARY.items():
            if q in term.lower() or q in d.lower():
                st.markdown(f"**{term}** - {d}")


{"Market pulse": page_market, "Explore an option": page_explore, "Compare options": page_compare,
 "News & context": page_news, "Learn the basics": page_learn}[page]()

st.divider()
st.caption("Educational tool only - not investment, tax or legal advice. Simulations use past data and cannot "
           "predict the future. Do your own research and consider a licensed fiduciary for personal decisions.")

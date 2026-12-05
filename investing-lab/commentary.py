"""Commentary: a built-in rule-based narrator (always on) plus optional Claude-written analysis.

The rule-based layer turns statistics into sentences so every page explains itself even with no API key.
The Claude layer (if an Anthropic API key is provided) reads live headlines + stats and writes context.
Both are written to educate - they describe trade-offs and scenarios, never "buy/sell X".
"""
import os

import numpy as np

from universe import ASSET_CLASSES

MODEL = "claude-opus-5-5"

SYSTEM = (
    "You are a patient investing teacher embedded in a personal finance dashboard. The reader is a "
    "statistics-literate beginner investor who wants to become financially literate. Explain what is going on, "
    "why it matters, which kinds of assets it tends to affect and in which direction, and what the bull and bear "
    "interpretations are. Use concrete mechanisms (rates, earnings, valuation, sentiment, flows). Be honest about "
    "uncertainty and use probabilities/ranges rather than predictions. Do not tell the reader to buy, sell or hold "
    "anything and do not give personalized advice; frame everything as education and considerations. "
    "Only state facts that appear in the provided data or headlines, or that are well-established background "
    "knowledge; if headlines are ambiguous, say so. Use short sections with markdown headers and bullets. "
    "Keep it under 450 words."
)


def pct(x, d=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:+.{d}f}%"


def pct_plain(x, d=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.{d}f}%"


def income_yield(info: dict):
    """Yearly income yield as a fraction. Yahoo's 'yield' is a fraction; 'dividendYield' is in percent."""
    if info.get("yield"):
        return info["yield"]
    if info.get("dividendYield"):
        return info["dividendYield"] / 100
    return None


# ---------------------------------------------------------------- rule-based narration
def asset_commentary(name: str, asset_class: str, s: dict, info: dict, macro: dict) -> list:
    """Bullet-point observations about one asset, in plain English."""
    if not s:
        return ["Not enough price history to analyze yet."]
    out = []
    cls = ASSET_CLASSES.get(asset_class, {})

    # Long-run record
    out.append(f"**Track record:** since {s['start']:%Y} ({s['years']:.0f} yrs of data) it has compounded at "
               f"**{pct_plain(s['cagr'])}/yr** with annual volatility of **{pct_plain(s['vol'], 0)}**. "
               f"Rule of thumb: in a typical year, expect returns within about ±{s['vol'] * 100:.0f} points of "
               f"average; in roughly 1 year out of 20, worse than -{2 * s['vol'] * 100:.0f} points.")
    if s.get("pct_1y_windows_up") is not None and not np.isnan(s["pct_1y_windows_up"]):
        out.append(f"**Odds of a positive year:** {pct_plain(s['pct_1y_windows_up'], 0)} of all rolling 12-month "
                   f"periods ended higher. Holding longer historically raised those odds for diversified funds.")
    if s["years"] < 25:
        out.append(f"**Small-sample warning:** only {s['years']:.0f} years of history, which may not include a full "
                   f"range of bad times (e.g., 2000-02 or 2008). Treat these numbers as optimistic or pessimistic "
                   f"depending on what that window happened to contain.")

    # Pain
    rec = (f"took **{s['recovery_days'] / 365:.1f} years** to recover" if s["recovery_days"]
           else "**has not fully recovered yet**")
    out.append(f"**Worst drop:** {pct(s['max_dd'], 0)} from {s['max_dd_peak']:%b %Y} to {s['max_dd_trough']:%b %Y}, "
               f"and {rec}. Ask yourself honestly whether you'd hold through that.")

    # Where it stands now
    cd = s["current_dd"]
    if cd > -0.03:
        where = "is at or near its all-time high"
    elif cd > -0.10:
        where = f"is {pct_plain(-cd, 0)} below its high - a normal pullback range"
    elif cd > -0.20:
        where = f"is {pct_plain(-cd, 0)} below its high - correction territory"
    else:
        where = f"is {pct_plain(-cd, 0)} below its high - bear-market territory"
    trend = ""
    if s["above_ma200"] is not None:
        trend = (" It trades **above** its 200-day average (a common sign the longer-term trend is up)."
                 if s["above_ma200"] else
                 " It trades **below** its 200-day average (the longer-term trend has turned down).")
    out.append(f"**Right now:** it {where}. 1-month {pct(s['ret_1m'])}, YTD {pct(s['ytd'])}, "
               f"1-year {pct(s['ret_1y'])}.{trend}")

    if s["vol_3m"] and s["vol"]:
        ratio = s["vol_3m"] / s["vol"]
        if ratio > 1.3:
            out.append(f"**Choppier than usual:** recent volatility ({pct_plain(s['vol_3m'], 0)}) is well above its "
                       f"long-run norm - the market is less sure about this one than usual.")
        elif ratio < 0.7:
            out.append("**Calmer than usual:** recent volatility is below its long-run norm. Calm periods don't last "
                       "forever; they often end abruptly.")

    # Valuation / income
    pe = info.get("trailingPE")
    fpe = info.get("forwardPE")
    if pe and asset_class in ("Individual stock", "Broad index fund", "Sector / theme ETF"):
        level = ("expensive vs. the ~16-20 long-run market average" if pe > 25 else
                 "around historical norms" if pe > 14 else "cheap by historical standards")
        out.append(f"**Valuation:** P/E of {pe:.1f} ({level}). You pay ${pe:.0f} for every $1 of yearly profit; "
                   f"a high P/E means investors expect fast growth - and react harshly if it doesn't come."
                   + (f" Forward P/E (next year's estimated profit) is {fpe:.1f}." if fpe else ""))
    y = income_yield(info)
    if y:
        out.append(f"**Income:** pays about {pct_plain(y, 2)}/yr in dividends/interest - that part of your return "
                   f"arrives as cash regardless of price moves.")
    # Yahoo reports netExpenseRatio in percent (0.03 = 0.03%), the older field as a fraction
    er = (info["netExpenseRatio"] / 100) if info.get("netExpenseRatio") else info.get("annualReportExpenseRatio")
    if er:
        out.append(f"**Cost:** expense ratio {pct_plain(er, 2)}/yr (${er * 10000:.0f} per $10,000 invested).")

    # Macro link
    if macro and asset_class in ("Bond fund", "Real estate (REIT)") and not np.isnan(macro.get("t10_3m_ago", np.nan)):
        d = macro["t10"] - macro["t10_3m_ago"]
        out.append(f"**Rate link:** the 10-yr Treasury yield is {macro['t10']:.2f}%, "
                   f"{'up' if d > 0 else 'down'} {abs(d):.2f} pts over 3 months - "
                   f"{'a headwind' if d > 0 else 'a tailwind'} for this asset's price.")
    if cls:
        out.append(f"**What would move it:** rises when {cls['rises_when'][0].lower() + cls['rises_when'][1:]} "
                   f"Falls when {cls['falls_when'][0].lower() + cls['falls_when'][1:]}")
    return out


def compare_commentary(a_name, b_name, sa, sb, amount, years, joint_prob_a_beats_b) -> list:
    out = []
    out.append(f"In the simulations, **{a_name} finished ahead of {b_name} in "
               f"{pct_plain(joint_prob_a_beats_b, 0)} of scenarios** over {years} years.")
    out.append(f"**Middle outcome:** ${sa['p50']:,.0f} vs ${sb['p50']:,.0f}. "
               f"**Bad case (5th pct):** ${sa['p5']:,.0f} vs ${sb['p5']:,.0f}. "
               f"**Good case (95th pct):** ${sa['p95']:,.0f} vs ${sb['p95']:,.0f}.")
    out.append(f"**Chance of ending below your ${amount:,.0f}:** {pct_plain(sa['prob_loss'], 0)} vs "
               f"{pct_plain(sb['prob_loss'], 0)}.")
    out.append(f"**Typical worst dip along the way:** {pct(sa['median_worst_dip'], 0)} vs "
               f"{pct(sb['median_worst_dip'], 0)} - the paper loss you'd likely sit through even if it ends well.")
    spread_a = sa["p95"] - sa["p5"]
    spread_b = sb["p95"] - sb["p5"]
    wider = a_name if spread_a > spread_b else b_name
    out.append(f"**The trade-off:** {wider} has the wider range of outcomes - more upside *and* more downside. "
               f"Higher expected return almost always comes bundled with a wider spread; the question is which "
               f"spread you can live with for your timeline.")
    if years <= 2:
        out.append("**Short horizon note:** over 1-2 years, random noise dominates for stocks. Money needed soon "
                   "is usually kept in low-volatility options for exactly that reason.")
    return out


# ---------------------------------------------------------------- Claude layer
def get_client(api_key: str = None):
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        import anthropic
        return anthropic.Anthropic(api_key=key)
    except Exception:
        return None


def ai_write(client, prompt: str) -> str:
    import anthropic
    try:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=4000,
            system=SYSTEM,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.AuthenticationError:
        return "⚠️ The Anthropic API key was rejected. Check it in the sidebar."
    except anthropic.RateLimitError:
        return "⚠️ Rate limited by the Anthropic API - try again in a minute."
    except anthropic.APIStatusError as e:
        return f"⚠️ Anthropic API error ({e.status_code}): {e.message}"
    except anthropic.APIConnectionError:
        return "⚠️ Couldn't reach the Anthropic API (network)."
    if resp.stop_reason == "refusal":
        return "The model declined to comment on this one."
    return "".join(b.text for b in resp.content if b.type == "text")


def headlines_block(items) -> str:
    return "\n".join(f"- [{i.get('source', '')}] {i['title']}" for i in items)


def macro_block(m: dict) -> str:
    return (f"Fed funds rate {m['fed_funds']:.2f}% (6 months ago {m['fed_funds_6m_ago']:.2f}%); "
            f"3-mo T-bill {m['t3m']:.2f}%; 2-yr {m['t2']:.2f}%; 10-yr {m['t10']:.2f}% "
            f"(3 months ago {m['t10_3m_ago']:.2f}%); CPI inflation {m['inflation_yoy']:.1f}% y/y "
            f"(as of {m['cpi_date']}); unemployment {m['unemployment']:.1f}%.")

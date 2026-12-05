# Investing Lab

An educational investing dashboard built with Python and Streamlit. It uses free data, near-live quotes, news with context, and Monte Carlo "what could $X become" comparisons. It is for learning, not investment advice.

![Market pulse](images/market-pulse.png)

## Pages

| Page | What it does |
|---|---|
| **Market pulse** | Index, rate and commodity tiles that refresh every 60 seconds, the S&P 500 intraday, six key economic numbers explained, and top headlines |
| **Explore an option** | About 45 curated assets, CDs and savings, or any ticker you type: a chart, stats, plain-English commentary, a "what is this" explainer, a projection and news |
| **Compare options** | 2–4 options with your own dollar amounts and time horizon: a fan chart, outcome table, distribution, commentary, and a backtest of what actually happened |
| **News & context** | Google News by topic or any search, with each headline tagged by theme and the assets that theme moves |
| **Learn the basics** | Asset types side by side, key ideas and a glossary |

![Compare options](images/compare.png)

## Projection method

- **Block bootstrap.** Each of 5,000 simulated futures is stitched together from random real 12-month stretches of monthly returns, going back up to 40 years. Using whole 12-month blocks keeps the momentum and volatility clustering in real markets.
- **Back-filled history.** Newer ETFs are extended back with an older equivalent fund (VOO←VFINX, BND←VBMFX, and so on), so 1987, 2000–02 and 2008 are in the sample.
- **Shared months.** When comparing options, every asset is resampled from the *same* months, so their real-world correlation is kept.
- **Forward-anchored mode.** Keeps the historical volatility but resets the average return to today's yield (bonds and cash) or earnings yield plus inflation (broad stock funds).
- CDs and savings are deterministic at the APY you enter.

## AI commentary (optional)

With an Anthropic API key, the "🧠 Explain…" buttons send the page's stats and headlines to Claude for a plain-English read. Without a key the app falls back to built-in rule-based commentary. Keys come from the sidebar, the `ANTHROPIC_API_KEY` environment variable or `.streamlit/secrets.toml`, which is git-ignored.

## Run it

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

`launcher.py` opens the same app in a native macOS window instead of a browser tab.

## Code

| File | Role |
|---|---|
| `app.py` | Streamlit UI |
| `universe.py` | The curated assets and asset-class explainers |
| `data.py` | Data fetching and caching |
| `analytics.py` | Stats and simulations |
| `news.py` | Headlines and theme tagging |
| `commentary.py` | Built-in narration plus the optional Claude layer |
| `theme.py` | Light and dark themes |
| `launcher.py` | Native desktop window |

## Data sources (all free)

- **Yahoo Finance** via `yfinance`: prices, fundamentals and ticker news. It is unofficial and occasionally rate-limited.
- **FRED** (St. Louis Fed): the Fed funds rate, Treasury yields, CPI and unemployment.
- **Google News RSS**: topic and search headlines.

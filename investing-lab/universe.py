"""The investable universe: every option the dashboard knows about, plus plain-English explainers.

Each asset belongs to an asset CLASS. The class carries the shared education (what it is, pros, cons,
what drives it, when it rises/falls). Individual assets add a short note of their own.

Fixed-rate products (CDs, high-yield savings, T-bills) have no ticker; their "price" never moves, so
they are modeled from a rate instead of price history.
"""

ASSET_CLASSES = {
    "Broad index fund": {
        "risk": 3,
        "what": "A single fund that owns hundreds or thousands of companies at once, in the same proportions as "
                "a market index like the S&P 500. You're buying a slice of the whole market instead of betting "
                "on one company.",
        "how_you_make_money": "Prices rise as the companies inside grow their profits; most also pay small "
                              "quarterly dividends (~1-2%/yr).",
        "pros": ["Instant diversification - one company failing barely matters",
                 "Very low fees (often 0.03%-0.10%/yr)",
                 "Historically ~10%/yr nominal for US large caps over long periods",
                 "No stock-picking needed; beats most professional managers over 15+ years"],
        "cons": ["Still falls with the market: -34% in early 2020, -50%+ in 2008",
                 "Can go years with no progress (2000-2012 was roughly flat for the S&P 500)",
                 "You own the expensive, overhyped companies too"],
        "drivers": ["Corporate earnings growth", "Interest rates (higher rates make future profits worth less today)",
                    "Inflation", "Economic growth / recession odds", "Investor sentiment"],
        "rises_when": "Earnings beat expectations, inflation cools, the Fed cuts or signals cuts, the economy grows "
                      "steadily without overheating.",
        "falls_when": "Recession fears, rising rates, inflation surprises, credit crises, or valuations that got "
                      "ahead of earnings and reset.",
        "best_for": "The core of most long-term portfolios (5+ year horizon).",
    },
    "Sector / theme ETF": {
        "risk": 4,
        "what": "A fund holding companies from one industry or theme - technology, semiconductors, energy, "
                "healthcare, etc. More concentrated than a broad index.",
        "how_you_make_money": "Price appreciation if the sector outperforms; some dividends.",
        "pros": ["Lets you lean into a trend you believe in without picking one company",
                 "Still diversified within the sector"],
        "cons": ["Whole sectors can crash together (tech -80% in 2000-02, energy -70% 2014-20)",
                 "Popular themes are often already expensive by the time they're popular",
                 "Higher fees than broad index funds"],
        "drivers": ["Sector-specific demand cycles", "Regulation", "Commodity prices (energy, materials)",
                    "Interest rates (hit growth/tech hardest)"],
        "rises_when": "The sector's demand story strengthens (e.g., AI spending for semiconductors, oil price "
                      "spikes for energy).",
        "falls_when": "The story disappoints, competition intensifies, regulation tightens, or money rotates "
                      "to other sectors.",
        "best_for": "A smaller 'tilt' on top of a broad core, if you have a view.",
    },
    "Individual stock": {
        "risk": 5,
        "what": "Ownership of one company. You share in its profits (and losses) directly.",
        "how_you_make_money": "The share price rises as the company grows earnings or as investors become "
                              "more optimistic; some companies pay dividends.",
        "pros": ["Highest upside - a single great company can 10x",
                 "You learn a lot by following a business closely",
                 "No fund fees"],
        "cons": ["Single-company risk: fraud, a failed product, or a CEO exit can drop it 30-90%",
                 "Most individual stocks underperform the index over their lifetime",
                 "Emotionally harder to hold through big swings"],
        "drivers": ["Quarterly earnings vs. expectations", "Guidance (what management says about the future)",
                    "Leadership changes", "Competition and market share", "Valuation (P/E) vs. growth",
                    "Macro factors (rates, recession)"],
        "rises_when": "Earnings and guidance beat expectations, new products succeed, margins expand.",
        "falls_when": "Earnings miss, guidance is cut, leadership turmoil, lawsuits/regulation, or the "
                      "valuation was priced for perfection and growth merely stays 'good'.",
        "best_for": "A limited slice of a portfolio you can afford to see swing wildly.",
    },
    "International fund": {
        "risk": 3,
        "what": "A fund of companies outside the US - developed markets (Europe, Japan) or emerging markets "
                "(China, India, Brazil).",
        "how_you_make_money": "Price appreciation + dividends (often higher dividends than US stocks). "
                              "Currency moves also add or subtract.",
        "pros": ["Diversifies away from the US economy and dollar", "Often cheaper valuations than US stocks"],
        "cons": ["Has trailed US stocks for most of the last 15 years",
                 "Currency risk: a strong dollar hurts your returns",
                 "Emerging markets add political/governance risk"],
        "drivers": ["The US dollar (weak dollar helps)", "Global growth", "Trade policy / tariffs",
                    "China's economy", "Local politics"],
        "rises_when": "The dollar weakens, global growth broadens beyond the US, trade tensions ease.",
        "falls_when": "The dollar strengthens, trade wars escalate, local political or debt crises.",
        "best_for": "Diversification within the stock portion of a portfolio.",
    },
    "Bond fund": {
        "risk": 2,
        "what": "A fund of loans to governments or companies. You collect interest; the fund's price moves "
                "opposite to interest rates.",
        "how_you_make_money": "Mostly interest income (the 'yield'), paid monthly. Prices rise when rates fall.",
        "pros": ["Much steadier than stocks", "Regular income",
                 "Often (not always) rises when stocks fall in a recession, cushioning a portfolio"],
        "cons": ["Rising rates cause losses - long-term bonds fell ~30%+ in 2022",
                 "Long-run returns well below stocks", "Inflation erodes fixed payments"],
        "drivers": ["Interest rates (the #1 factor)", "Inflation expectations", "Credit risk (for corporate bonds)",
                    "Duration: longer-term bonds swing much more per 1% rate change"],
        "rises_when": "Rates fall - usually when inflation cools or recession fears grow and the Fed cuts.",
        "falls_when": "Rates rise - inflation heats up, the Fed hikes, or government deficits push yields up.",
        "best_for": "Stability and income; money needed in 2-7 years; balancing stock risk.",
    },
    "Treasury / cash-like fund": {
        "risk": 1,
        "what": "Very short-term US government debt (T-bills) or money-market funds. The closest thing to cash "
                "that still earns interest.",
        "how_you_make_money": "Interest only. The price barely moves.",
        "pros": ["Backed by the US government - essentially no default risk",
                 "Treasury interest is exempt from state income tax",
                 "Can sell any trading day"],
        "cons": ["Return roughly equals short-term rates - often barely beats inflation",
                 "Yield drops quickly when the Fed cuts rates"],
        "drivers": ["The Federal Reserve's policy rate"],
        "rises_when": "Yield rises when the Fed raises rates.",
        "falls_when": "Yield falls when the Fed cuts rates.",
        "best_for": "Emergency funds, money needed within ~1-2 years, parking cash while deciding.",
    },
    "Gold / commodities": {
        "risk": 3,
        "what": "Funds that track the price of gold (or other commodities) directly.",
        "how_you_make_money": "Only price appreciation - gold pays no interest or dividends.",
        "pros": ["Historically a hedge during crises, currency debasement, and high inflation",
                 "Low correlation with stocks"],
        "cons": ["No income; can go a decade flat or down (gold peaked 2011, didn't regain it until 2020)",
                 "Driven by sentiment - hard to value"],
        "drivers": ["Real interest rates (rates minus inflation - gold likes low/negative real rates)",
                    "The US dollar", "Central-bank buying", "Geopolitical fear"],
        "rises_when": "Real rates fall, the dollar weakens, geopolitical or financial-system fear spikes.",
        "falls_when": "Real rates rise, the dollar strengthens, calm markets reduce demand for safety.",
        "best_for": "A small diversifier (often 0-10% of a portfolio).",
    },
    "Real estate (REIT)": {
        "risk": 3,
        "what": "Funds of companies that own income-producing property - apartments, warehouses, cell towers, "
                "data centers - and must pay out most of their income.",
        "how_you_make_money": "High dividends (~3-4%) plus price appreciation as rents grow.",
        "pros": ["Real-estate exposure without being a landlord", "Higher income than most stocks"],
        "cons": ["Very rate-sensitive (they borrow a lot)", "Dividends taxed as ordinary income",
                 "Office real estate has struggled since remote work"],
        "drivers": ["Interest rates", "Occupancy and rent growth", "Property values"],
        "rises_when": "Rates fall, rents rise, demand for property types (e.g., data centers) grows.",
        "falls_when": "Rates rise, recessions hit occupancy, specific property types fall out of favor.",
        "best_for": "Income-oriented diversification.",
    },
    "Crypto": {
        "risk": 5,
        "what": "Digital assets like Bitcoin and Ethereum. No earnings or cash flows; value comes from adoption "
                "and what others will pay.",
        "how_you_make_money": "Price appreciation only (staking yields aside).",
        "pros": ["Has had enormous returns in some periods", "Trades 24/7",
                 "Growing institutional adoption via ETFs"],
        "cons": ["Extreme swings: -70% to -80% drawdowns have happened multiple times",
                 "No cash flows to anchor value", "Regulatory uncertainty; scams and exchange failures"],
        "drivers": ["Liquidity / interest rates (risk appetite)", "Regulation", "ETF inflows",
                    "Bitcoin halving supply cycles", "Sentiment"],
        "rises_when": "Easy money, regulatory clarity, big inflows, speculative euphoria.",
        "falls_when": "Tightening liquidity, exchange collapses, crackdowns, risk-off markets.",
        "best_for": "Only money you can genuinely afford to lose most of.",
    },
    "Certificate of deposit (CD)": {
        "risk": 1,
        "what": "A bank deposit locked for a fixed term (3 months-5 years) at a guaranteed rate.",
        "how_you_make_money": "Fixed interest. You know the exact ending balance on day one.",
        "pros": ["FDIC-insured up to $250k per bank", "Guaranteed rate - locks in today's yield if rates fall",
                 "Zero market risk"],
        "cons": ["Early withdrawal penalty (often 3-12 months of interest)",
                 "Fully taxable interest", "If rates rise you're stuck at the old rate",
                 "Can lose to inflation"],
        "drivers": ["Fed policy rate and Treasury yields at the time you open it"],
        "rises_when": "New CD rates rise when the Fed hikes or Treasury yields climb.",
        "falls_when": "New CD rates fall when the Fed cuts - your existing CD is unaffected.",
        "best_for": "Money with a known future date (house down payment, tuition) where you can't risk a loss.",
    },
    "High-yield savings": {
        "risk": 1,
        "what": "An online-bank savings account paying far more than a traditional savings account.",
        "how_you_make_money": "Variable interest, paid monthly.",
        "pros": ["FDIC-insured", "Withdraw anytime with no penalty", "No market risk"],
        "cons": ["Rate floats - drops when the Fed cuts", "Fully taxable", "Rarely beats inflation by much"],
        "drivers": ["Fed policy rate; bank competition for deposits"],
        "rises_when": "The Fed raises rates.",
        "falls_when": "The Fed cuts rates.",
        "best_for": "Emergency fund (3-6 months of expenses) and short-term savings.",
    },
}

# ticker -> (display name, asset class, one-line note)
ASSETS = {
    # Broad index funds
    "VOO":  ("Vanguard S&P 500 ETF", "Broad index fund", "The 500 largest US companies; the default 'buy the market' fund."),
    "VTI":  ("Vanguard Total Stock Market ETF", "Broad index fund", "~3,600 US companies of every size."),
    "QQQ":  ("Invesco Nasdaq-100 ETF", "Broad index fund", "100 largest Nasdaq non-financials - heavily tech; more volatile than the S&P 500."),
    "DIA":  ("SPDR Dow Jones Industrial Avg ETF", "Broad index fund", "30 blue-chip companies, weighted by share price (an old-fashioned method)."),
    "IWM":  ("iShares Russell 2000 ETF", "Broad index fund", "2,000 small US companies - more sensitive to the domestic economy and rates."),
    "SCHD": ("Schwab US Dividend Equity ETF", "Broad index fund", "Quality companies with long dividend records; tilts to value, less tech."),
    # Sector / theme
    "XLK":  ("Technology Select Sector SPDR", "Sector / theme ETF", "S&P 500 tech companies."),
    "SMH":  ("VanEck Semiconductor ETF", "Sector / theme ETF", "Chip makers - the core 'AI hardware' trade."),
    "XLE":  ("Energy Select Sector SPDR", "Sector / theme ETF", "Oil & gas companies; moves with crude prices."),
    "XLV":  ("Health Care Select Sector SPDR", "Sector / theme ETF", "Pharma, insurers, devices; historically defensive."),
    "XLF":  ("Financial Select Sector SPDR", "Sector / theme ETF", "Banks, insurers, brokers; likes a steeper yield curve."),
    "XLU":  ("Utilities Select Sector SPDR", "Sector / theme ETF", "Power & water utilities; bond-like and defensive, now also an AI-power-demand play."),
    # Individual stocks
    "AAPL": ("Apple", "Individual stock", "iPhone, services, wearables. Huge buybacks."),
    "MSFT": ("Microsoft", "Individual stock", "Cloud (Azure), Office, AI partnerships."),
    "NVDA": ("NVIDIA", "Individual stock", "Dominant AI chip (GPU) maker; extremely sensitive to AI capex expectations."),
    "GOOGL": ("Alphabet (Google)", "Individual stock", "Search ads, YouTube, Google Cloud, Waymo."),
    "AMZN": ("Amazon", "Individual stock", "E-commerce plus AWS cloud, which drives most profit."),
    "META": ("Meta Platforms", "Individual stock", "Facebook, Instagram, WhatsApp ads; heavy AI spending."),
    "TSLA": ("Tesla", "Individual stock", "EVs, energy storage, autonomy bets; valuation driven heavily by future narrative."),
    "AMD":  ("AMD", "Individual stock", "CPUs and the main GPU challenger to NVIDIA."),
    "AVGO": ("Broadcom", "Individual stock", "Networking chips, custom AI chips, software."),
    "BRK-B": ("Berkshire Hathaway", "Individual stock", "Warren Buffett's conglomerate - insurance, railroads, energy, big stock portfolio."),
    "JPM":  ("JPMorgan Chase", "Individual stock", "Largest US bank."),
    "V":    ("Visa", "Individual stock", "Payment network; earns a sliver of global spending."),
    "COST": ("Costco", "Individual stock", "Membership warehouse retailer; steady, richly valued."),
    "JNJ":  ("Johnson & Johnson", "Individual stock", "Pharma and medical devices; long dividend history."),
    "KO":   ("Coca-Cola", "Individual stock", "Classic defensive dividend stock."),
    # International
    "VXUS": ("Vanguard Total International Stock ETF", "International fund", "Everything outside the US, developed + emerging."),
    "VEA":  ("Vanguard FTSE Developed Markets ETF", "International fund", "Europe, Japan, Canada, Australia, etc."),
    "VWO":  ("Vanguard FTSE Emerging Markets ETF", "International fund", "China, India, Taiwan, Brazil, etc."),
    # Bonds
    "BND":  ("Vanguard Total Bond Market ETF", "Bond fund", "Broad US investment-grade bonds; medium duration (~6 yrs)."),
    "TLT":  ("iShares 20+ Year Treasury Bond ETF", "Bond fund", "Long-term Treasuries - very rate-sensitive (~17 yr duration)."),
    "TIP":  ("iShares TIPS Bond ETF", "Bond fund", "Inflation-protected Treasuries; principal adjusts with CPI."),
    "LQD":  ("iShares Investment Grade Corporate Bond ETF", "Bond fund", "Bonds from large, financially solid companies."),
    "HYG":  ("iShares High Yield Corporate Bond ETF", "Bond fund", "'Junk' bonds - higher yield, behaves partly like stocks."),
    # Cash-like
    "SGOV": ("iShares 0-3 Month Treasury Bond ETF", "Treasury / cash-like fund", "T-bills in ETF form; yield ≈ Fed policy rate."),
    "BIL":  ("SPDR 1-3 Month T-Bill ETF", "Treasury / cash-like fund", "Similar to SGOV."),
    # Gold / commodities
    "GLD":  ("SPDR Gold Shares", "Gold / commodities", "Tracks the price of gold bullion."),
    "SLV":  ("iShares Silver Trust", "Gold / commodities", "Tracks silver; more volatile than gold, partly industrial."),
    # Real estate
    "VNQ":  ("Vanguard Real Estate ETF", "Real estate (REIT)", "Broad US REITs."),
    # Crypto
    "BTC-USD": ("Bitcoin", "Crypto", "The original and largest cryptocurrency; fixed 21M supply."),
    "ETH-USD": ("Ethereum", "Crypto", "Programmable blockchain; 'platform' for apps and stablecoins."),
}

# Fixed-rate products: no ticker. Default rate pulled from a FRED Treasury series minus a typical spread;
# the user can override with the APY they're actually offered.
FIXED_PRODUCTS = {
    "CD_1Y":  ("1-Year CD", "Certificate of deposit (CD)", "DGS1", -0.2, 1.0),
    "CD_3Y":  ("3-Year CD", "Certificate of deposit (CD)", "DGS3", -0.3, 3.0),
    "CD_5Y":  ("5-Year CD", "Certificate of deposit (CD)", "DGS5", -0.3, 5.0),
    "HYSA":   ("High-yield savings account", "High-yield savings", "DGS3MO", -0.4, None),
}

# Market dashboard tickers
INDEXES = {
    "^GSPC": "S&P 500",
    "^IXIC": "Nasdaq Composite",
    "^DJI": "Dow Jones",
    "^RUT": "Russell 2000",
    "^VIX": "VIX (fear gauge)",
    "^TNX": "10-yr Treasury yield",
    "GC=F": "Gold futures",
    "CL=F": "Crude oil (WTI)",
    "BTC-USD": "Bitcoin",
    "DX-Y.NYB": "US dollar index",
}

RISK_LABELS = {1: "Very low", 2: "Low", 3: "Moderate", 4: "High", 5: "Very high"}


def all_options():
    """Every option as (key, display label) - tickers and fixed products together."""
    opts = [(t, f"{t} - {v[0]}") for t, v in ASSETS.items()]
    opts += [(k, f"{v[0]}") for k, v in FIXED_PRODUCTS.items()]
    return opts


def class_of(key):
    if key in ASSETS:
        return ASSETS[key][1]
    if key in FIXED_PRODUCTS:
        return FIXED_PRODUCTS[key][1]
    return "Individual stock"  # unknown ticker the user typed in


def name_of(key):
    if key in ASSETS:
        return ASSETS[key][0]
    if key in FIXED_PRODUCTS:
        return FIXED_PRODUCTS[key][0]
    return key

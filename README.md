# Kendall Grimes — Projects

Statistics student at Texas A&M and volleyball analyst. This repo holds projects I've written or collaborated on: sports models built on play-by-play data, an investing education dashboard, and two small web apps I built for my own use.

**Tools:** R · Python · statistical modeling · logistic regression · random forests · Monte Carlo simulation · Streamlit · data visualization · HTML / CSS / JavaScript · React

| Project | What it is | Built with |
|---|---|---|
| 🏐 [Volleyball Expected Statistics](volleyball-xstats/) | A situational expected-stats model (xKills, xAssists, xBlocks, xAces) for every touch in NCAA D1 volleyball | R |
| 🏈 [College Football Run-Game Capstone](capstone-cfb/) | Team capstone predicting first downs and rushing touchdowns from 390,000 plays | R |
| 📈 [Investing Lab](investing-lab/) | An investing education dashboard with live market data, news context and block-bootstrap projections | Python · Streamlit |
| 💼 [JobTracker](job-tracker/) | A job-search organizer for applications, contacts and documents | React |
| 📚 [Semester Tracker](semester-tracker/) | A semester assignment planner with due-date warnings | HTML · JavaScript |

---

### 🏐 [Volleyball Expected Statistics (xStats)](volleyball-xstats/)

Box scores count every swing the same. This model, built from scratch in R, scores every attack, set, block, dig and serve against the league rate for the same situation: pass quality, attacker position, attack code and number of blockers. The result is a set of above-expected metrics that compare players on what they did relative to what each situation allowed. The idea comes from expected goals (xG) in soccer.

<a href="volleyball-xstats/"><img src="volleyball-xstats/images/methodology-cover.png" width="300" alt="xStats methodology report"></a>

**[Read the methodology (PDF)](volleyball-xstats/xstats-methodology.pdf)**

### 🏈 [College Football Run-Game Capstone](capstone-cfb/)

STAT 482 capstone (team of four). Using 2023–2025 FBS play-by-play data, we built an expected-yards model (xYards and yards above expected), a logistic regression for first-down probability (**78% accuracy, AUC 0.752**) and a random-forest rushing touchdown model (**AUC 0.880**).

<a href="capstone-cfb/"><img src="capstone-cfb/images/first-down-by-distance.png" width="600" alt="First-down probability by distance and down"></a>

**[Read the final report (PDF)](capstone-cfb/capstone-final-report.pdf)**

### 📈 [Investing Lab](investing-lab/)

A Streamlit app for learning how investments behave. It shows live market and economic data, tags news headlines with the assets they affect, and compares options with 5,000-path block-bootstrap simulations of real historical returns. An optional Claude layer explains each page in plain English.

<a href="investing-lab/"><img src="investing-lab/images/compare.png" width="80%" alt="Investing Lab comparison page"></a>

### 💼 [JobTracker](job-tracker/) · [live demo](https://kendall-g-9.github.io/Kendall-Grimes-Projects/job-tracker/)

A single-file React app for running a job search: an application pipeline, recruiter contacts with follow-up reminders, versioned résumés and quick links to job boards. All data stays in the browser.

<a href="job-tracker/"><img src="job-tracker/images/dashboard.png" width="80%" alt="JobTracker dashboard"></a>

### 📚 [Semester Tracker](semester-tracker/) · [live demo](https://kendall-g-9.github.io/Kendall-Grimes-Projects/semester-tracker/)

A planner for a semester's coursework, written without any libraries. It covers every assignment across five classes, color-coded by course, with due-soon warnings and per-class progress.

<a href="semester-tracker/"><img src="semester-tracker/images/tracker.png" width="80%" alt="Semester tracker"></a>

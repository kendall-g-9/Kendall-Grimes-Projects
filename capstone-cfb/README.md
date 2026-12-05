# Predicting Play Scoring Success in College Football

STAT 482 capstone, Texas A&M, spring 2026. Team: Kendall Grimes, Cale King, Lauren Perry and Race Zwieg.

**[Read the final report (PDF)](capstone-final-report.pdf)**

## Question

What actually drives a successful running play? We broke scoring down into its parts (yards, then first downs, then touchdowns) and modeled each one on the offensive run game.

## Data

NCAA Division I FBS play-by-play for 2023–2025: over 600,000 plays and 212 variables, cleaned to about 390,000 run-relevant plays. We dropped kicking plays and 78 redundant columns. We also engineered features: distance bins, field-position bins, box count and personnel counts parsed from text fields.

## Models

| Model | Method | Result |
|---|---|---|
| **xYards / Yards Above Expected** | Average yards for each situation (down, distance bin, field position, run concept, personnel), using situations with at least 10 plays | A context-adjusted measure of team rushing efficiency |
| **First-down probability** | Logistic regression, checked against a random forest | 78.0% test accuracy, AUC 0.752 |
| **xTD (rushing touchdown probability)** | Random forest (`ranger`, tidymodels) | AUC 0.880. Distance to the goal line and goal-to-go are the top predictors |

![Distribution of expected yards](images/xyards-distribution.png)

![First-down probability by distance and down](images/first-down-by-distance.png)

## Findings

- Distance to go dominates conversion probability. With distance held fixed, success rises with each down.
- Box count is misleading on its own. Heavy boxes show higher success because they appear in short-yardage situations.
- QB sneaks (71%), trick plays (38%) and fullback runs (35%) have the highest first-down rates, mostly because of the situations they are called in.
- Yards Above Expected ranks teams on rushing efficiency independent of play-calling tendencies and game script.

## Built with

R: tidyverse, glm, randomForest, ranger / tidymodels, pROC and ggplot2.

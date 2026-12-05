# Volleyball Expected Statistics (xStats)

<img src="images/methodology-cover.png" align="right" width="260" alt="Methodology report cover">

Box-score volleyball stats count every swing the same. A middle attacking a perfect set against no block and an outside swinging out of system into a double block both go down as one attack. This project asks a different question: **given the exact situation a player faced, how well did they perform?**

The idea is borrowed from expected goals (xG) in soccer and applied to touch-level play-by-play data for all of NCAA Division I, built from scratch in R.

**[Read the full methodology (PDF)](xstats-methodology.pdf)**

<br clear="right">

## How it works

1. **Every touch is a row.** Serves, passes, sets, attacks, blocks and digs from match play-by-play, each with who touched it, the skill, the grade, the court zones and the rally outcome.
2. **Each touch gets a situation.** For an attack: the quality of the pass before it (in-system, out-of-system, freeball, overpass), the attacker's position, the attack code and the number of blockers.
3. **Each situation gets a league rate.** `P(kill | situation) = kills / attacks` across the season, using only situations with at least 30 attempts so that rare situations don't produce noisy probabilities.
4. **The rate is joined back to every touch.** A player's expected kills (xK) are the sum over their swings. **Kills Above Expected** is `Σ(actual kill − xKill)`, and **KAx%** divides by attempts so high- and low-volume players can be compared.

The same logic extends to setting (xAssist), blocking (xBlock, solo vs. assist), digging and serving (xAce, xServeError).

## Metrics

| Skill | Metrics |
|---|---|
| Attacking | xKill, xError, xEfficiency, Kills Above Expected (KAx), KAx% |
| Setting | xAssist, Assists Above Expected |
| Blocking | xBlock, xSolo, xAssist-block, Blocks Above Expected |
| Serving | xAce, xServeError |
| Defense | xDig |

## Uses

- **Recruiting and the transfer portal:** separate a player's production from the quality of the chances they got.
- **Opponent scouting:** find the situations where an opponent's attackers do better or worse than expected.
- **Setter evaluation:** credit the quality of the set, not just whether the hitter finished it.

## Limitations

- The base rates pool all of D1, with no adjustment for opponent strength.
- Set location is approximated by the set code, since there is no ball-tracking data.
- Results depend on consistent tagging. Auto-tagged data has missing or inconsistent grades and codes.
- Baselines need refitting each season as the game changes.

## Built with

R: data processing, situational modeling and reporting.

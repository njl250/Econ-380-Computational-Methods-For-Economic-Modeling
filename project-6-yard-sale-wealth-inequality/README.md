# Project 6: Fair Trades, Unfair World?

**Question:** 1,000 people start with the same wealth and trade only through fair coin flips. Where does the wealth end up, and can a tax stop it from concentrating?

## Model

This is the **yard-sale model** (Hayes 2002; Boghosian et al.). Each round, every agent is paired with a random partner and the pair flips a fair coin. The loser pays the winner 10% of the *poorer* partner's wealth. No trade is rigged, and total wealth never changes. Inequality is measured with the Gini coefficient and the share of wealth held by the top 10 agents. Many independent economies are run in parallel (`ProcessPoolExecutor`, seed 380) to get sampling distributions and confidence intervals.

## Key results

- **Fair trades still produce extreme inequality.** After 20,000 rounds the Gini reaches 0.985 and the 10 richest people hold 73% of all wealth. A loss costs the poorer agent a larger share of what they have, so they gradually lose their ability to recover.
- Across 30 independent economies, the mean Gini after 5,000 rounds is 0.949 (range 0.945–0.954).
- **Even a tiny flat wealth tax, redistributed equally, changes the outcome.** A rate of about 0.22% per round brings the mean Gini down to 0.5.
- **A progressive tax works better than a flat tax that collects the same amount.** It gives a mean Gini of 0.233 versus 0.341. The difference is highly significant (Welch t = −92.8, p ≈ 10⁻⁵⁶).

![Inequality over time](figures/step2_inequality_path.png)

## Files

- `project6.py`: the simulation, Gini and top-10 measures, Monte Carlo sampling, and the flat and progressive tax experiments (about 2 minutes on a laptop)
- `project6_verify.py`: checks wealth conservation, a two-agent closed-form result, edge cases (no stakes, 100% tax), and the Gini on known cases
- `journey.md`: predictions, pseudocode and reflection

# Project 2: Does It Matter Who Proposes?

**Question:** Gale-Shapley deferred acceptance always produces a stable matching. Is that matching fair, or does the side that proposes come out ahead?

## Model

I implemented Gale-Shapley on a balanced market of 100 men and 100 women (`market_balanced_100.json`). I ran it once with men proposing and once with women proposing, then compared the rank each person got (0 means their first choice).

## Key results

| Group | Mean rank when proposing | Mean rank when receiving |
|-------|-------------------------|--------------------------|
| Men   | 4.04 | 21.20 |
| Women | 4.01 | 19.61 |

- Proposing improves a person's average rank by about 16 places. Both sides show this.
- Paired t-tests and Wilcoxon tests put the gap at p < 10⁻¹².
- No one is ever made worse off by being on the proposing side. All 100 people on each side do at least as well, and 76 do strictly better.

![Rank difference distribution](figures/rank_difference_distribution.png)

## Files

- `project2.py`: the algorithm, the two runs, and the statistics
- `project2_verify.py`: consistency, completeness, stability and no-harm checks
- `market_balanced_100.json`, `market_two_tier_20x18.json`: preference data
- `journey.md`: planning, pseudocode and reflection, including which side I would let propose

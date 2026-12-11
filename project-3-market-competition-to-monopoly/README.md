# Project 3: From Perfect Competition to Monopoly

**Question:** What happens to price, quantity and welfare as a market goes from 50 competing sellers down to a single firm?

## Model

The market is built from individual `Consumer` and `Producer` agents. The market-clearing price is found by searching for it rather than solving for it: raise the price when there is a shortage and lower it when there is a surplus. I compared fixed step sizes (1, 5, 10 and 20) against an adaptive step-halving search. The monopoly cases search the demand curve for the profit-maximizing price.

## Key results

| Case | Setup | Price | Qty | Welfare | DWL |
|------|-------|-------|-----|---------|-----|
| 1 | 50 sellers | $193.01 | 118 | $23,447 | $0 |
| 2 | 30 sellers | $282.30 | 83 | $21,367 | $0 |
| 3 | 10 sellers | $422.44 | 25 | $8,284 | $0 |
| 4 | 10 sellers merge | $396.36 | 34 | $11,264 | $0 |
| 5 | Monopolist with 10× budget | $315.07 | 73 | $19,799 | $5,974 |
| 6 | Competitive benchmark for Case 5 | $133.89 | 147 | $25,774 | $0 |

- With fewer sellers, capacity runs out before supply meets demand. Price rises and welfare falls, but there is still no deadweight loss.
- The richer monopolist in Case 5 uses only about 21% of its capacity. It prices above marginal cost and gives up 74 trades that would have happened under competition, creating about $6,000 of deadweight loss.
- The fixed step of 20 never converges. The adaptive search does.

![Case 5 market](figures/case5_market.png)

## Files

- `project3.py`: agents, price search, all six cases, and the figures
- `project3_verify.py`: checks the surplus identity, zero DWL in competitive cases, and that no buyer or seller ends up with negative surplus
- `journey.md`: planning, results tables and a reflection for each case

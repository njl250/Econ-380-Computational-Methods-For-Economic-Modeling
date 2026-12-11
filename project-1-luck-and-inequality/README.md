# Project 1: Luck and Inequality

**Question:** If five people start with the same amount and face the same fair odds, do they stay roughly equal, or does luck alone split them into winners and losers?

## Model

Everyone starts with $10. Each round, each person flips a fair coin: heads adds $1 and tails subtracts $1. The simulation runs 20 rounds for 5 people and reports each person's path and how far they end from the starting point.

## Takeaway

Even with identical starting points and identical rules, the coin flips spread people out. That makes it hard to read real-world inequality as purely earned, because some of it can be luck. Project 6 comes back to this question for a whole economy.

## Files

- `project1.py`: the random-walk simulation
- `project1_verify.py`: checks that every step is exactly ±1 and that final values stay within the possible range
- `journey.md`: planning and reflection
- `sample_output.txt`: output from one run (results change each run because the coin flips are random)

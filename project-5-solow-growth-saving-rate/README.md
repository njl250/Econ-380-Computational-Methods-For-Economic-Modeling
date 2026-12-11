# Project 5: Save More, Get Richer?

**Question:** A country saves 15% of its income. An advisor says raising the rate to 50% will make it richer. Is that true, and if so, for whom and when?

## Model

This is a Solow growth model run as a year-by-year recurrence: Y = A·K^α·L^(1−α), with α = 1/3, δ = 0.05 and n = 0.002. Capital accumulates from saving and depreciates, and the labor force grows each year. The simulation has to reproduce the theoretical steady state and the golden rule, and it then traces the transition after the saving rate changes.

## Key results

| Saving rate | Income per worker y* | Consumption per worker c* |
|-------------|----------------------|---------------------------|
| 15% | 1.698 | 1.444 |
| 33.3% (golden rule) | 2.532 | **1.688** |
| 50% | 3.101 | 1.550 |

- **On income, the advisor is right.** Steady-state output per worker rises with the saving rate.
- **On consumption, the advisor is wrong past the golden rule.** Any rate above s = α = 1/3 lowers long-run consumption, because the extra capital mostly goes to replacing depreciation.
- **The timing cuts against him too.** Consumption drops right after the switch, and the gains come later, if they come at all.
- A higher saving rate raises the level of income, not its long-run growth rate. Long-run growth comes from technology.

![Consumption vs saving rate](figures/part4_consumption_vs_saving.png)

## Files

- `project5.py`: the model, steady states, golden rule, transitions, growth rates, and the α = 1 case with no steady state
- `project5_verify.py`: eight checks against the closed-form steady state and golden rule (8/8 pass)
- `journey.md`: planning and reflection

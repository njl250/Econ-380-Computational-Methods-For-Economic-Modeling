# Project 4: Two Ways to Take Two Dollars

**Question:** The government needs $2 from a consumer with $20. Should it use an excise tax on one good or take the $2 as a lump sum?

## Model

The consumer has Cobb-Douglas utility (α = 1/3), with p_B = $1 and p_A = $2. Each tax becomes a root-finding problem:

1. **The consumer's tangency condition:** MRS − p_B/p_A = 0
2. **The government's revenue condition:** t·B(t) − 2 = 0

Both are solved with a **Newton-Raphson solver written from scratch** (no SciPy). The solver reports how it stopped (converged, flat derivative, left the domain, or hit the iteration cap), so a failure can't be mistaken for an answer.

## Key results

| Regime | Tax rate | B* | A* | Utility |
|--------|----------|----|----|---------|
| Lump-sum | n/a | 6.00 | 6.00 | **6.000** |
| Excise | t* = 0.429 | 4.67 | 6.67 | 5.919 |

- **The lump-sum tax wins.** Both bundles cost exactly $18 at true prices. The excise tax distorts relative prices, so the consumer substitutes away from B and ends up worse off.
- At α = 0.1 or below, no excise rate can raise $2 at all, and the solver reports this correctly instead of returning a number.
- **Part 6 is a warning case.** With U = B² + A², the tangency condition appears to favor the excise tax. A corner check shows the real optimum is a corner bundle, which reverses the conclusion. A root finder can't tell you what it found.

![Tax comparison](figures/part4_excise_tax.png)

## Files

- `project4.py`: the solver, the consumer problem, both taxes, the α sweep, and the Part 6 corner case
- `project4_verify.py`: checks against closed-form answers, plus a corner check that should pass in Parts 2–5 and fail in Part 6
- `journey.md`: predictions, derivations, pseudocode and reflection

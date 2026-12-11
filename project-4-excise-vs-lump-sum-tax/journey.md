### Project 4: Two Ways to Take Two Dollars
The question this project answers:

A government needs to raise $2 from a consumer who has $20. It has two ways to do it:

### An excise tax — a per-unit tax on one good, B. The price of B goes up; the consumer buys less of it; the government collects the tax on every unit still bought. It sets the rate at whatever level raises exactly $2.

### A lump-sum tax — take the $2 directly. Income falls to $18. Prices do not move.

Same money raised either way. Which one leaves the consumer better off, and by how much? And does the answer depend on how much the consumer likes B?

You almost certainly have a prediction already. Write it down before you compute anything — the second question in particular. Most people get it backwards, and finding out why is the economics of this project.

# My prediction: Before running any simulation, I predict that the lump-sum tax is better because the price ratios of goods in the market remain the same. The consumer has $2 less in income, and picks the newer utility maximization combination of goods they could afford. There is only an income effect here (the budget constraint shifts). With an excise tax on a particular good, the price of B changes, which alters the price ratio (slope of the BC), and the BC rotates. There is both an income and substitution effect in here. If a large share of a consumer's income/budget comes from Good B, the government only needs to raise the tax rate slightly to generate $2 in tax revenue and make the excise tax have a similar effect to that of the lump-sum tax. While the lump-sum tax is the better option, the excise tax generates "less pain" when the consumer really likes Good B.

To answer it you will build a root-finding algorithm by hand, discover that it can hand you a confident wrong answer, and then use it — twice, one call nested inside the other — to solve a policy question that intro micro usually settles with a picture.

### Setup
## Cobb-Douglas consumer:

U(B, A) = B^α · A^(1−α)
p_B = 1,   p_A = 2,   W = 20,   R = 2

The base case uses α = 1/3. Part 5 varies α; everything else stays fixed.

### Planning

# Predict both answers. Which tax leaves the consumer better off? As α rises — the consumer likes B more — does the excise tax hurt them more, or less, relative to the lump-sum? Commit to a direction and a one-sentence reason.

The lump-sum tax will leave the consumer better off (as described above). Since, as α rises, the consumer likes B more, the excise tax hurts the consumer less relative to the lump-sum tax because when α rises, Good B takes up a larger share of the consumer's budget, meaning the tax base is now larger and the government can use a smaller tax rate to generate the $2 in tax revenue that it needs. A smaller tax rate minimizes the relative price distortions (substitution effects) from the excise tax.

# Formalize each tax as an optimization problem. For each regime, what is maximized, subject to what? Write the two budget constraints. What is the one thing the excise tax changes that the lump-sum tax does not?

1. Lump-Sum Tax Regime:

- max_(B,A) U(B,A) = B^αA^(1-α)
- subject to: P_B(B) + P_A(A) = W - R 
            => B + 2A = 18

In words, we seek to maximize the consumer's utility subject to the budget constraint, but instead of being equal to their income (W), it is equal to what is left after R = $2 in tax revenue is subtracted. I also plug in P_B = $1 and P_A = $2 into the budget constraint.

2. Excise Tax Regime:

- Let t be the tax rate that the government chooses to reach its revenue target
- max_(B,A) U(B,A) = B^αA^(1-α)
- subject to: (P_B + t)(B) + P_A(A) = W
            ==> (1 + t)B + 2A = 20
- The government's revenue: t x B = 2

In words, we seek to maximize the consumer's utility subject to the budget constraint where the we take into account both government revenue (t x B = $2), and how much the consumer spends on B (P_B x B) and on A (P_A x A).

# Find the root problems. The consumer’s tangency condition is one. There is a second one hiding in the excise tax — the government has to find the rate that raises exactly $2. Write down what function that rate is a root of, and notice what evaluating that function requires.


1. Root Problem: Solving for the Consumer's Tangency Condition
The consumer's tangency is when the MRS = P_B/P_A (the price ratio in the market).

Using U(B,A) = B^αA^(1-α), the MRS becomes:

MRS = MU_B/MU_A = (αA)/((1-α)B)

To turn the MRS into a single-variable function, I manipulate the budget constraint:

A = (W - P_B(B))/P_A

We need to find the root of MRS - P_B/P_A = 0

=> α((W - P_B(B))/P_A)/((1-α)B) - P_B/P_A = 0

The root will tell us the optimal quantity (B*) the consumer would choose at P_B. This can be plugged back into A, to determine A*.

For the lump-sum problem, Income (W) is W - R (or W - 2) and we solve for B* that way.

2. Root Problem: Figuring Out the Government's Tax Rate t

For the excise tax problem, this inner problem is required.

We will find the root of the following equation:

t x B(t) -2 = 0

where B(t) is the B* the consumer will choose when facing a price P_B + t.

To evaluate the excise tax problem, we should first solve for B* to obtain an expression B(t). Using that expression from B(t), the inner function can solve the government's room problem to find t. Essentially, this will use a nested program where finding B(t) is the outer problem. The outer problem then iteratively adjusts t by calling the inner problem in every iteration.

# Starting guesses. Newton-Raphson needs one for each root problem. Where will you start each, and why? For the consumer’s problem, sketch MRS − p_B/p_A as a function of B before you decide.

We will make a plot of g(B) = α((W - P_B(B))/P_A)/((1-α)B) - P_B/P_A to visualize before making an itial guess. I will then look at the behavior of g(B). To better examine the functional form I',m going to plug in numbers for the parameters and let α = 1/3.

g(B) = ((1/3)(20 - B)/((2/3)B)) - 0.5
    = ((20 - B)/2B) - 0.5
    = (10/B) - 0.5 - 0.5
    = (10/B) - 1

This general functional-form takes that of a hyperbola. At B = 0, g(B) is undefined, because there is a vertical asymptote. As B increases, g(B) approaches 0. Since for any B > 0, g(B) is decreasing and concave up (g'(B) < 0 and g''(B) > 0). Since this domain of 0 to infinity is quite large, I will choose my starting point to be somewhere around the middle of the domain.

Algebraically, the root of g(B) = 0 for the plugged in parameters is

10/B = 1
10 = B
B = 10

Additionally, we can compute an expression for how much B they would consume, if they consume zero units of A:

A = (W - P_B(B))/P_A
0 = (W - P_B(B))/2
W - P_B(B) = 0
B = W/P_B

Plugging in numbers we get:
B = 20/1 = 20

This is actually quite important, because it tells us that at the maximum amount of B consumed, given a person's budget, g(B) < 0.

Based on the behavior of the function, where its root is, and where the end B is, we know the root must lie between B = 0 and B = W/P_B.

Therefore, I conclude that our initial guess should be around the middle of this range:

B_0 = W/(2P_B) = 10

For the government's tax problem I will also examine the behavior of h(t) via a plot: 

h(t) = tB(t) - 2

The demand function for B* (I remember this from intermediate micro, because we've done so many examples with Cobb-Douglas utility functions!) is B* = αW/P_B (and conversely for A* = (1-α)W/P_A).

Therefore, B(t) = αW/(P_B + t)

The government's revenue function is:

Revenue(t) = tB(t) = αWt/(P_B + t) = 2

==> h(t) = αWt/(P_B + t) - 2

Plugging in our parameters to better inspect the behavior, I get:

h(t) = (1/3)(20)t/(1 + t) - 2
    = (20/3)t/(1 + t) - 2

Solving algebraically for the root I get:

(20/3)t = 2(1 + t)
20t = 6(1 + t)
20t = 6t + 6
14t = 6
t = 6/14 = 3/7 ≈ 0.4286

Some behaviors I notice are that at t = 0, revenue is 0, and h(0) = -2.

Additionally, I notice that the function is monotonically increasing and concave down (h'(t) > 0 and h''(t) < 0). This makes sense because as we move from t = 0, to t = 3/7, h(t) increasings from a negative value and gets closer to 0.

I would therefore start t_0 somewhere between 0 and 0.4286, such as 0.2.

t_0 = 0.2

# Where should the excise tax become impossible? An excise tax on B can never collect more than the consumer spends on B. Work out, before running anything, the α below which no rate can raise $2.

Revenue(t) = tB(t) = αWt/(P_B + t)

If we take the limit of Revenue(t) as t approaches infinity, we approach αW. This tells us the maximum revenue the government can obtain, because there is a horizontal asymptote and the function asymptotically increases to αW. Therefore, for the government to raise $2 in tax revenue, the maximum possible revenue must be at least $2.

αW >= 2
α >= 2/W
α > = 2/20
α > = 0.10

For any α < 0.10, the excise tax would become impossible, because even if the government charged an infinite tax rate t, their revenue would never reach $2.

### Part 1: Build the tool, and see that it does not know what it found

Work with
f(x) = ln(x) + (x − 6)³ − 4x + 30          x > 0

# Derive f′(x) and f″(x) by hand and write them as functions.

f'(x) = 1/x + 3(x-6)^2-4        x > 0
f''(x) = -1/x^2 + 6(x-6)        x > 0

# Implement Newton-Raphson yourself. No scipy anywhere in this project. Your function must return how it stopped — converged, flat derivative, left the domain, hit the iteration cap — not just a number. Everything downstream depends on the caller being able to tell a failure from an answer.

# Pseudocode

FUNCTION f(x):
    RETURN ln(x) + (x - 6)^3 - 4*x + 30

FUNCTION df(x):
    RETURN 1/x + 3*(x - 6)^2 - 4

FUNCTION d2f(x):
    RETURN -1/x^2 + 6*(x-6)

FUNCTION newton_raphson(f, df, x0, tol=1e-8, max_iter=100_000):
    x = x0

    FOR iter FROM 1 TO max_iter:
        # Check domain constraint (x > 0 for ln(x))
        IF x <= 0:
            RETURN {
                "status": "left_domain", 
                "root": None, 
                "iterations": iter
            }

        y = f(x)
        dy = df(x)

        # Check for flat derivative (division by near-zero)
        IF abs(dy) < 1e-12:
            RETURN {
                "status": "flat_derivative", 
                "root": x, 
                "iterations": iter
            }

        # Newton step
        x_next = x - y / dy

        # Check convergence criterion
        IF abs(x_next - x) < tol OR abs(y) < tol:
            RETURN {
                "status": "converged", 
                "root": x_next, 
                "iterations": iter
            }

        x = x_next

    # Hit iteration cap
    RETURN {
        "status": "hit_max_iter", 
        "root": x, 
        "iterations": max_iter
    }

# Find a root of f.

To find a root of f, call newton_raphson(f, df, x0 = some_number). Then in a talbe list, the starting guess, whether it converged, and the root. Also make a plot of the function and label the root to help visualize.

**Result (from project4.py):**

| x_0 | Converged | Root x* |
|---|---|---|
| 2.0 | Yes | 3.397121 |

Saved as `part1_root_of_f.png`.

# Now point the same code at f′ — a critical point of f is a root of f′. Run it from at least five starting guesses spread across 3 to 10, and report what each returned in a table.

To do this call newton_raphson(df, d2f, x0 = some_number) where some_number is in each of [3, 4.4, 5.8, 7.2, 8.6, 10] and report what each returned in a table of x_0, convergence status, and f(x) = 0, and if each point is a local maximum (f''(x*) < 0), local minimum (f''(x*) > 0), or an inflection point (f''(x*) = 0). This is using the Second Derivative Test. In the table make f'' and the classification of the critical point as two separate columns. Also make a plot of the original function f and label each point found to visualize where local maxima, local minima, and inflection points are.

You will get more than one answer, and one start will fail outright. Nothing in the output says which answer is the maximum. Work out how to tell without a plot, and write the test you used in your journey.

**Result (from project4.py):**

| x_0 | Status | x* (root of f') | f''(x*) | Classification |
|---|---|---|---|---|
| 3.0 | converged | 4.875295 | -6.7903 | local maximum |
| 4.4 | converged | 4.875295 | -6.7903 | local maximum |
| 5.8 | converged | 4.875295 | -6.7903 | local maximum |
| 7.2 | converged | 7.134289 | 6.7861 | local minimum |
| 8.6 | converged | 7.134289 | 6.7861 | local minimum |
| 10.0 | converged | 7.134289 | 6.7861 | local minimum |

Saved as `part1_critical_points.png`.

The test: evaluate f''(x*) at each converged root -- f''(x*) < 0 means local maximum, f''(x*) > 0 means local minimum, f''(x*) ≈ 0 (within a small tolerance) means inflection point. That only needs the sign of one number at the point Newton-Raphson already found, so it tells max from min without ever plotting anything.

In this run, every one of the six starting guesses converged -- none hit left_domain, flat_derivative, or hit_max_iter -- contrary to the "one start will fail outright" expectation above. All six landed on one of exactly two critical points: x* = 4.875 (a local maximum) or x* = 7.134 (a local minimum). No inflection point turned up for this f.

This is the warm-up, and it is the whole point: the tool is not trustworthy on its own. The rest of the project is about how you find out whether the number it hands you is the answer.

### Part 2: The consumer's problem is a root problem

At the best affordable bundle, the marginal rate of substitution equals the price ratio. Written as MRS − P_B/P_A = 0, that is a function of B whose root is the optimum.

# Derive the MRS for Cobb-Douglas. Write g(B) = MRS − P_B/P_A, with A eliminated using the budget constraint.

g(B) = α((W - P_B(B))/P_A)/((1-α)B) - P_B/P_A (as shown earlier)

If we take the derivative with respect to B:

g'(B) = -αW/((1-α)(P_A)(B^2))

# Solve it with your Newton-Raphson from Part 1, for α = 1/3, no tax.

# Report the bundle and the budget spent.

Show the budget line and indifference curves and the labeled tangency condition in a plot.

**Result (from project4.py):**

| Method | B* | A* | Budget spent |
|---|---|---|---|
| Newton-Raphson | 6.666667 | 6.666667 | $20.0000 |
| Closed form (theory) | 6.666667 | 6.666667 | $20.0000 |

Known-answer check vs. closed form: max gap = 8.88e-16 (PASS). Saved as `part2_consumer_optimum.png`.

Cobb-Douglas has a closed-form solution — derive it. Your solver must reproduce it. This is your first known-answer check, and it comes from theory rather than from the code.

Solving for g(B) = 0, we get B* (the demand function for B)

αW - αP_B(B) = P_B - αP_B(B)
=> B* = αW/P_B

A* = (1-α)W/P_A

Plugging in our parameter values and using α = 1/3, we get:

B* = (1/3)(20)/1 = 20/3 units of good B

A* = (2/3)(20)/2 = 20/3 units of good A

The budget spent on A and B should add up to $20 (W):

(1)(20/3) + 2(20/3) = 6.67 + 13.33 = 20

### Part 3: The Lump-Sum Tax

# Income falls from 20 to 18. Prices unchanged. Re-solve.

B*lump = α(W-R)/P_B = (1/3)(18)/1 = 6

A*lump = (1-α)(W-R)/P_A = (2/3)(18)/2 = 6

# Report the bundle, its utility, and what the bundle is worth at the true prices p_B = 1, p_A = 2.

Also on the same indifference curve plot, draw this situation where there is a lump sum tax and label the new optimal bundle.

**Result (from project4.py):**

| Method | B* | A* | U(B*,A*) | Worth @ true prices |
|---|---|---|---|---|
| Newton-Raphson | 6.000000 | 6.000000 | 6.000000 | $18.0000 |
| Closed form (theory) | 6.000000 | 6.000000 | 6.000000 | $18.0000 |

Known-answer check vs. closed form: max gap = 8.88e-16 (PASS). Utility change vs. no tax: -0.6667 (lower, as expected -- income fell and nothing else did). Saved as `part3_lump_sum_tax.png` (the lump-sum budget line, indifference curve, and labeled optimum, alongside the no-tax case).

### Case 4: The excise tax: a root problem wrapped around a root problem

The government adds t per unit to the price of B. The consumer now faces p_B + t and re-optimizes. Revenue is t × B(t), where B(t) is what the consumer chooses at that price.

# Write a function revenue(t) that, for a trial rate t, solves the consumer’s problem at price p_B + t (Part 2’s solver, again) and returns t × B.

B(t) = αW/(P_B + t) = (1/3)(20)/(1 + t) = 20/(3(1 + t))

Revenue(t) = tB(t) = 20t/(3(1 + t))

Revenue(t) will be solved in the inner iteration of each outer iteration on the utility maximization part.

# Find the t that makes revenue(t) = 2. That is a root of revenue(t) − 2, so solve it with your Newton-Raphson, again. Each step of the outer solver calls the inner solver. Same function, two levels.

20t/(3(1 + t)) - 2 = 0

Algebraically: 20t = 6(1+t)
20t = 6 + 6t
14t = 6
t = 6/14 = 0.429

**Result (from project4.py):** solving the outer Newton-Raphson -- which calls the inner consumer-problem solver at price p_B + t on every single evaluation of its own residual -- gives t* = 0.428571 (= 3/7, matching the closed form above) in 5 iterations.

Also add to the indifference curve plot demonstrating the effect of the lump sum tax and label the optimal consumption bundle.

**Result (from project4.py):** saved as `part4_excise_tax.png` -- no tax, lump-sum tax, and excise tax now shown together, each with its own budget line, indifference curve, and labeled optimum.

# Report t*, the consumer’s bundle at that rate, its utility, the revenue actually collected, and what the bundle is worth at the true prices.

From the algorithm, we get t* = 0.4286. B* = 4.667.

**Result (from project4.py):**

| Method | t* | B* | A* | U(B*,A*) | Revenue | Worth @ true prices |
|---|---|---|---|---|---|---|
| Newton-Raphson | 0.428571 | 4.666667 | 6.666667 | 5.919360 | $2.0000 | $18.0000 |
| Closed form (theory) | 0.428571 | 4.666667 | 6.666667 | 5.919360 | $2.0000 | $18.0000 |

Known-answer check vs. closed form: max gap = 8.88e-16 (PASS).

Note: A* comes out to 6.666667 -- exactly the no-tax A* -- because a Cobb-Douglas consumer always spends a fixed (1-α) share of income W on A regardless of B's price, so a tax that only touches p_B never moves A*.

# Now put Parts 3 and 4 side by side. Two bundles, same $2 raised. Compare the utilities. Compare what each bundle is worth at true prices. You should find the second comparison surprising given the first — and the explanation is the answer to the project’s question. Write it down.

**Result (from project4.py):**

| Regime | t* | B* | A* | U(B*,A*) | Raised | Worth @ true prices |
|---|---|---|---|---|---|---|
| Lump-sum tax | n/a | 6.000000 | 6.000000 | 6.000000 | $2.0000 | $18.0000 |
| Excise tax | 0.428571 | 4.666667 | 6.666667 | 5.919360 | $2.0000 | $18.0000 |

Lump-sum tax leaves more utility, despite both bundles being worth exactly the same $18.00 at true prices.

While the lump-sum tax resulted in a slightly higher utility, I was surprised how little the difference was. My indifference curve plot demonstrates how negligable the difference is. It also shows how the lump-sum tax shifts the budget line whereas the excise tax rotates the budget line.

### Part 5: Sweep α. Predict first.

# Before running: fill in the table in your journey with predictions — for each α, will the excise rate needed be higher or lower than the base case? Will the consumer be hurt more or less than at α = 1/3?

| α | Excise rate t* vs. base case (α = 1/3) | Consumer harm vs. base case |
|---|---|---|
| 0.12 | Higher | Hurt more |
| 0.15 | Higher | Hurt more |
| 0.20 | Higher | Hurt more |
| 0.25 | Higher | Hurt more |
| 1/3 | base case | base case |
| 0.50 | Lower | Hurt less |
| 0.75 | Lower | Hurt less |
| 0.90 | Lower | Hurt less |

# Run Parts 3 and 4 for the above values of α, chosen so that at least two fall in the region you identified in Planning where the excise tax cannot raise $2. For each converged case report t*, both utilities, and the gap between them. For each failed case report what your solver said and why.

**Result (from project4.py):**

| α | Status | t* | U(lump) | U(excise) | Gap (lump − excise) |
|---|---|---|---|---|---|
| 0.05 | left_domain | n/a | 7.639764 | n/a | n/a |
| 0.10 | zero_division | n/a | 6.968893 | n/a | n/a |
| 0.12 | converged | 5.000000 | 6.776612 | 6.072842 | 0.703770 |
| 0.15 | converged | 2.000000 | 6.543601 | 6.166036 | 0.377564 |
| 0.20 | converged | 1.000000 | 6.267964 | 6.062866 | 0.205098 |
| 0.25 | converged | 0.666667 | 6.099314 | 5.964530 | 0.134783 |
| 1/3 (base case) | converged | 0.428571 | 6.000000 | 5.919360 | 0.080640 |
| 0.50 | converged | 0.250000 | 6.363961 | 6.324555 | 0.039406 |
| 0.75 | converged | 0.153846 | 8.625732 | 8.608798 | 0.016934 |
| 0.90 | converged | 0.125000 | 12.133547 | 12.125733 | 0.007814 |

For each failed case, what the solver actually said:
- **α = 0.05 → `left_domain`:** the starting guess itself (half of the closed-form root) came out negative, so Newton-Raphson's very first domain check (t ≤ 0) tripped before it ever evaluated revenue(t).
- **α = 0.10 → `zero_division`:** computing that same starting guess required dividing by (α·W − R), which is exactly zero at this α — a Python `ZeroDivisionError`, caught and reported rather than left to crash the run.

Also, make a plot of t as a function of α and label each point.

**Result (from project4.py):** saved as `part5_alpha_sweep.png` — t* plotted against α for every converged case, each point labeled, with a vertical line marking the base case. The infeasible α = 0.05 and 0.10 simply have no point on the curve.

# Compare to your predictions.

**Result (from project4.py):** every converged case matches the predictions above exactly — t* is higher and the utility gap is bigger than the base case for every α < 1/3 (0.12–0.25), and t* is lower and the gap is smaller for every α > 1/3 (0.50–0.90).

The failed cases are not a nuisance to be avoided. They are a result. If your solver returns a converged number for an α where you have already proven no rate can raise $2, your code has a bug — and this is how you found it.

# You will also find that the two unreachable cases fail with different messages. Explain both, in terms of what revenue(t) is doing as t grows.

**Result (from project4.py):** the two messages trace back to two different things revenue(t) does as t grows, on either side of the α = 0.10 boundary:
- **α < 0.10 (e.g. α = 0.05):** revenue(t) = αWt/(1+t) has a horizontal asymptote at αW, which is strictly *below* R here (αW = 1.0 < R = 2). No matter how large t gets, revenue(t) never reaches R — it approaches 1.0 and stops. Solving the closed-form formula t = RP_B/(αW − R) for the root plugs in a negative denominator, producing a nonsense negative "root." Feeding that straight in as Newton-Raphson's starting guess trips the solver's own domain check (t ≤ 0) immediately.
- **α = 0.10 exactly:** now αW = R exactly (2.0 = 2.0), so revenue(t)'s asymptote coincides with the target. revenue(t) gets arbitrarily close to R but only reaches it in the limit t → ∞ — there is no finite root at all. Algebraically this shows up as the closed-form formula's denominator (αW − R) being exactly zero, a division by zero rather than a merely-wrong sign.

In other words, α values greater than 0.10 will converge, because otherwise we are at the horizontal asymptote or at a negative t*, which is outside of the domain of our revenue function and a negative excise tax rate does not make sense.

### Part 6: Break it

# Keep everything — prices, income, R, the tangency condition, both solvers. Change only the utility function to U(B, A) = B² + A²

# Derive its MRS, and run the whole pipeline — consumer’s optimum, lump-sum, excise — exactly as before. Report the tax comparison it gives you.

MRS = MU_B/MU_A
MRS = 2B/2A = B/A

This is the case where the consumer's preferences/utility are convex actually, and the MRS between the two goods is a ratio B/A, which depends on both quantities of goods.

Setting this equal to the price ratio gives us the tangency condition:

B/A = P_B/P_A = 1/2
B/A - 0.5 = 0 is the equation we would want the root of to find the interior solution

B = 0.5A

Plugging this into the budget constraint, we get:

0.5(1)A + (2)A = W
2.5A = W
A* = 2W/5
B* = W/5

If W = 20, A* = 8 and B* = 4.

Run the root problem (all cases again, but now on the new utility function) to find this interior solution exactly as before. Also make a plot of the indifference curves with the interior solutions for the cases of no tax, lump-sum tax, and excise tax.

# Now find the best affordable bundle a completely different way: scan the budget line. Many bundles, compute each utility, keep the best.

Implement this using a grid search over the 2d-plane. Also be sure to check the corner solutions. Keep the best utility. Visualize the true optimal bundles in a separate indifference plot for the cases of no tax, lump-sum tax, and excise tax.

# Compare. Then say what your Part 4 “policy conclusion” was actually comparing.

# Your solver will converge. Nothing will error. The Part 1 code is correct. Something else is wrong, and it is not in the code.

Since the utility function in this scenario was convex (unlike the usual concave preferences diminishing marginal utility situation), the first-order tangency condition is necessary, but not sufficient to state that the solution is an optimal. When we have convex preferences, it is important to also check the corner solutions where the consumer buys all of good A (and none of good B) or all of good B (and none of good A). Furthermore, looking at the plot of indifference curves, we see that the optimal solutions are always at the corner where B is the only good being consumed. Evaluating the policies, we see that the excise tax still leaves the consumer at a lower utility than the lump-sum tax. Again, this is because the lump-sum tax generates an income effect (shifts the budget line), while the excise tax generates both an income and substitution effect (rotates the budget line).

If we instead assumed that the interior tangency conditions were the maximum consumption bundles, we would have incorrectly found that the excise tax actually generated more utility than the lump-sum tax. This is incorrect, because the interior condition is not a maximum. The corner solution consuming only B produced a higher utility and therefore, is the optimal bundle. The code and root-finding algorithm don't demonstrate this. This comes from violating concave preferences and using a convex utility function instead.

### Verification Checks

For each check, your journey must say what you are testing, what value you expect and where that expectation comes from, and what would count as a failure. The expectation has to come from somewhere other than the code being tested — otherwise you are checking that the code agrees with itself. Implement these tests independently of the code in project4.py. That is re-create any code and variable assignments necessary. Also add comments to the code that describe the test and expected result

#### 1. Closed-form check

# Closed-form check. Cobb-Douglas gives B* and A* in closed form, and — if you work it out — t* as well. Your solvers must match, to tolerance.

**What is tested:** the numerical solvers' B*, A*, and t* against the closed-form (analytical) values.

**Expected values & source:** for α = 1/3, W = 20, p_B = 1, p_A = 2, R = 2, the closed-form values are

t* = 3/7 ≈ 0.42857, B*_excise = 4.66667, A*_excise = 6.00000

**Pass/fail criteria:** pass if the numerical solver's outputs match the analytical formulas to within tolerance; fail otherwise.

#### 2. The theorem check

# The theorem check. The excise bundle, priced at true prices, costs exactly W − R. So the lump-sum consumer could have bought it, and chose not to. Therefore lump-sum utility ≥ excise utility, for every α, always. This is a theorem, not an observation; if your numbers ever violate it the numbers are wrong. Check it for every α you ran.

**What is tested:** whether U_lump ≥ U_excise holds across every run in the α sweep.

**Expected values & source:** the excise bundle (B_excise, A_excise), priced at the true market prices (p_B, p_A), costs

p_B × B_excise + p_A × A_excise = W − R = $18.00

Since this bundle was available to the lump-sum consumer, who instead chose (B_lump, A_lump), revealed preference guarantees U_lump ≥ U_excise.

**Pass/fail criteria:** pass if U_lump ≥ U_excise − tolerance for all α in [0.15, 0.95]; fail if U_excise > U_lump at any point.

#### 3. Revenue and budget

# Revenue and budget. The outer solver must actually hit R, and each bundle must exhaust its budget, to tolerance.

**What is tested:**
1. Total tax revenue collected equals R = $2.00.
2. Consumer expenditure under taxed prices exhausts income W = $20.00.

**Expected values & source:**

t* × B* = R = 2.00, and (p_B + t*) × B* + p_A × A* = W = 20.00

**Pass/fail criteria:** pass if |t* × B* − 2.00| < tolerance and |(p_B + t*) × B* + p_A × A* − 20.00| < 0.00001; fail otherwise.

#### 4. Termination

# Termination. Your solver must never return a number when it failed. Feed it an α you have proven unreachable and confirm the caller can tell.

**What is tested:** solver failure when fed a mathematically unreachable parameter (α = 0.05).

**Expected values & source:** to collect R = $2.00 from a Cobb-Douglas consumer with W = $20.00, total expenditure on Good B must exceed revenue (αW > R, so α > 0.10). At α = 0.05, expenditure on B is only $1.00, making $2.00 of tax revenue impossible.

**Pass/fail criteria:** pass if the solver returns `success = False` and `None` for numerical outputs; fail if it returns numbers, or crashes without reporting failure.

#### 5. The corner check

# The corner check. Is the solver’s bundle at least as good as both ends of the budget line? It should pass in Parts 2–5 and fail in Part 6 — and if you had run it there before reporting the policy conclusion, you would have caught it.

**What is tested:** whether the candidate interior bundle strictly beats both endpoints (corners) of the budget line.

**Expected values & source:**
- **Parts 2–5 (Cobb-Douglas):** the interior tangency is the global maximum. At the corners (20, 0) and (0, 10), U = 0. Expected: **PASS** (U_interior > U_corners).
- **Part 6 (U = B² + A²):** indifference curves are concave. The tangency point (4, 8) yields U = 80, whereas the corner (20, 0) yields U = 400. Expected: **FAIL** (U_tangency < U_corner).

**Pass/fail criteria:** pass if Parts 2–5 pass the check AND Part 6 fails the check.

### AI Interaction

I had already derived any equations and solved any roots algebraically in the Planning section by hand (the tangency condition, the government's revenue equation, f/f'/f'', and the Newton-Raphson pseudocode). I gave Claude all of the derivations and how to implement the algorithm with the pseudocode directly one part at a time. Along the way, Claude caught two algebra mistakes in my own derivations before I did where I mistakenly confused P_A and P_B in one of my equations. It not only used the correct equation in the code, it paused its writing to warn me that I derived a formula incorrectly. I was then able to change it before Claude proceeded with the code. For Part 5, I gave my predictions and asked Claude to fill in a prediction table, in markdown format, before running anything. Once my predictions were in, I had it implement part 5.

Part 6, I told it to use the new utility function, U = B^2 + A^2, and implement the tangency condition exactly like before, and when it tried to jump ahead to checking corner solutions before I had asked for that step, I told it to hold off. Only once I was able to analyze the economics behind convex preferences, did I  asked for Claude to implement the grid search on the budget-line. Claude's own grid-search numbers that showed the "interior solution" was actually a corner case being missed. I also had it fix the policy comparison table in parts 3 to 4 that only used the tangency points to evaluate, rather than the true optimal bundles. For the Verification Checks, I wrote the five criteria, expected values, and pass/fail conditions myself. I then had Claude implement them self-contained. I also used Claude for formatting my plots, such as fixing labels of consumption bundles that overlapped plot curves.

### Reflection

1. Which tax, and why? State the result with numbers. Then explain it using what each bundle is worth at true prices. What exactly does the excise tax do to the consumer that the lump-sum does not?

The lump-sum tax is the superior option because under both convex and concave utility functions, if we compare the optimal consumption bundles, the utility is higher when a lump-sum tax is imposed, instead of an excise tax on a specific good B. Under the Coob-Douglas Utility function with (α = 1/3$), the lum-sum tax yields a utility of 6.000, while the excise tax yields a utility of 5.9194. While the difference in utility is small, the lump-sum tax still generates higher satisfaction. Going back to economic theory, this makes sense because a lump-sum tax only affects the consumer's income, leaving prices unchanged. On the other hand, an excise tax on good B changes the price of B which can distort the consumers substitutability between goods (the price ratio changes generating a substitution effect) and an effective decrease in "real" income.

The excise tax bund (B* = 4.67, A* = 6.00), when evaluated at true market prices (P_B = 1, P_A = 2), costs 1(4.67) + 2(6.00) = $16.67. However, when the lump-sum tax is imposed, the consumer spends $18 at true market prices (with the $2 taken from their original income of $20 as government tax revenue).

The excise tax effectively produces a situation where the consumer is not spending their entire budget due to a deadweight loss of approximately $18.00 - $16.67 = $1.33. This $1.33 never ends up in the hands of the government or the consumer and is in essence the welfare that was lost to society.

2. The α result. Was your prediction right? Explain the direction in terms of the tax rate the government needed and how it changed with α. What does this say about taxing something people buy only a little of?

My economic prediction about α was correct, because the higher α, the more of a consumer's budget is spent on good B. This increases the tax base that the government has to generate revenue, and thus the government can charge a lower tax rate to collect the $2.00 it needed. When α is low, the tax base is tiny, and the government needs to charge a high tax rate to collect $2.00.

Taxing a good that people only like a little requires a high tax rate to generate a given amount of government revenue. This can generate a larger deadweight loss and heavily distory consumption behavior.

3. The unreachable region. Why can’t an excise tax on B raise $2 from a consumer with α = 0.05? What did your solver report there, and what would it have meant if it had reported a number?

An excise tax on good B cannot generate $2 of revenue from a comsumer with α = 0.05, because the revenue function, which I derived earlier has a horizontal asymptote of αW and is bounded at this value. If α = 0.05 and W = 20, αW = $1 which is less than the revenue the government needs to raise. Because we need an infinite tax rate t* to achieve $2 revenue at this α, this revenue target is impossible to reach. My solver reported that we've left the domain of our function and correctly terminated, instead of trying to return a number. If the solver had returned a number, it would have meant that the code was using something that was not feasible like a negative quantity or a negative price.

4. Part 6. Your solver converged, and the policy comparison it produced was between two bundles that were each the worst available. Whose fault is that? Name the specific assumption that held in Parts 2–5 and failed here, and say whether any amount of care in the code could have caught it.

This is not the algorithm or the code's fault, it is the economist's, or whoever planned out the planning document. Since the first-order condition is only necessary and sufficient if we have concave preferences (satisfied in cases 2-5), when this assumption is violated (case 6), we have to look at other points, such as corner solutions. The first-order condition under the convex utility function was actually the worst option (a local minimum rather than a local maximum). The Newton-Raphson Algorithm will tell you when you've arrived at a root or critical point, but it won't tell you if that critical point is a maximum, minimum, or neither. Interestingly enough, even though I didn't have Claude implement the code for part 6 all at once, Claude tried to fix my planning document to tell me that the tangency condition is not sufficient and that we need to look for corner solutions. I knew this already beforehand from intermediate micro, but I followed part 6 one step at a time. This could have been also been caught by the code, because it knows that we should always evaluate the second order conditions to determine if a critical point is a maximum or minimum, since we never truly know if concave preferences is something we can assume.

5. The real world. A gas tax is an excise tax on driving; a flat annual vehicle registration fee is a lump-sum tax on the same thing. Several states have recently added flat annual fees on electric vehicles to replace lost gas-tax revenue. Using this project, explain what happened to the gas tax’s base and why the state changed instruments. Then give one reason a government might prefer the excise tax anyway.

As more and more drivers switch to electrive vehicles, consumption on gaseline drops (α_gas decreases). When α_gas decreases, the tax base becomes smaller and the government may need to charge a high excise-tax rate. If α_gas falls too low, raising a sufficient amount of revenue may not even be attainable. Therefore, to generate revenue, states have switched to a lump-sum tax on EVs. The government might prefer an excise tax anyways because driving a gas-vehicle has a negative externality (such as traffic, carbon emissions, and pollution). One way to internalize the external costs is through a Pigouvian tax which is an excise tax that ensures that the marginal private cost alligns with the marginal social cost and prevents overconsumption. A lump-sum tax may not help with internalizing these costs.

6. The tool. You used one Newton-Raphson function three ways: on f′, on the consumer’s tangency condition, and around the consumer’s problem to find the tax rate. In which of the three did the starting guess matter most, and how did you decide where to start?

In part 1 on f', every one of the initial guesses converged. Depending on the intial guess, the convergence led to a different critical point (one was the local maximum and one was the local minimum).

On parts 2-3 in the consumer's tangency condition, the starting guess mattered the most. Back in Planning, I derived B_0 = W/(2P_B) = 10 by sketching g(B) and noting its root had to lie between B = 0 (undefined) and B = W/P_B = 20 (where g(B) < 0), so I picked the value halfway between 0 and 20. That guess only works at α = 1/3 though, since it never actually depends on α. When Part 5 reused the same solver for α = 0.12–0.25, that fixed guess overshot straight into a negative B and hit left_domain, because g'(B) scales with α and gets flatter as α shrinks while the true root moves toward B = 0.

Around the consumer's problem to find the tax rate in Part 4, the starting guess mattered far less. I derived t_0 = 0.2 in Planning the same way, by sketching h(t) and halving its root . Unlike B_0, that guess is built from a formula that depends on α, so t_0 changed with α and never broke on its own, even though it calls the same root-finding algorithm internally at each iteration in the outer loop.
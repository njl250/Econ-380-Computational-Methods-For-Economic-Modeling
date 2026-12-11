#### Project 5: Save More, Get Richer?
### The question this project answers
## A country saves 15% of its income every year. An advisor arrives with a plan: “Save more and you’ll be richer. Raise the saving rate to 50%. Is the advisor right? For whom, and when?

You almost certainly have an answer already. Write it down before you build anything — in particular, answer these four, in one line each:

# Will the country’s income per worker be higher in the long run?

Yes, the country's income per worker will be higher in the long run, because the country is saving more, which raises the steady-state capital stock per worker, which translates into higher income per worker.

# Will its consumption per worker be higher in the long run? Is more saving always better, or is there a point where it stops helping?

It depends, but not necessarily. If the steady state is above the Golden Rule steady state (which is the steady state that maximizes consumption), increasing the savings rate just decreases consumption per worker in the long-run. Only when a country's steady state is below the Golden Rule will increases in the savings rate raise consumption per worker.

# When does anyone start to benefit — next year, or later?

Later. A higher savings rate reduces consumption today, but by investing in the future, income per worker can be higher which can lead to more consumption in future generations.

# Will the country grow faster, or just end up at a higher level?

The country will just end up at a higher level. While in the beginning of transitioning between the old and new steady states there will be faster growth, but in the long-run the new steady state is reached and capital stock per worker and income/output per worker growth rates remain constant. The growth rate is 0 in the steady state if there is no technological progress. If there is technological progress, the long run growth rate depends on the technological progress rate.

The model you build will answer all four. It agrees with the advisor on some of them and disagrees sharply on others, and the interesting part is which.

To answer it you will build the Solow growth model as a recurrence — this year’s economy produces next year’s — step it forward, find where it settles, run it under several saving rates, and watch what happens to a country that changes its mind partway through.

### Setup — the economy
## One good, produced from capital K and labor L:

# Y = A · K^α · L^(1−α)          A = 1,   α = 1/3
# Each year, three things happen to the aggregates:

# K_next = K + s·Y − δ·K         people save a share s of income; capital wears out at rate δ
# L_next = (1 + n)·L             population grows at rate n
# with δ = 0.05 and n = 0.002. Start with K_0 = 100 and L_0 = 100, so capital per worker begins at 1.

# Everything you care about is per worker: k = K/L, y = Y/L, and consumption c = (1 − s)·y — what people actually get to eat after saving.

### Two results from theory, given to you
## You are not asked to derive these. They come from intermediate macro; you will use them as known answers your code has to reproduce.

# The steady state. If the economy settles, it settles at

# k* = ( s·A / (n + δ) ) ^ ( 1 / (1 − α) )
# and at that point saving per worker exactly equals what is needed to replace worn-out capital and equip new workers: s·y* = (n + δ)·k*.

# The Golden Rule. Steady-state consumption c* is largest when the saving rate equals capital’s share of income: s = α. Saving more than that raises income but lowers consumption, because every extra unit of capital beyond that point produces less than it costs to maintain.

### Planning

# Stocks and flows. K and L are measured at a moment; saving and depreciation happen between moments. Over T years, how many values of K will you store, and how many values of saving? (Part 1 of the async material.)

Over T years, you will store T + 1 values of K (because the start also counts as 1 value and then there are T more years) and T values of saving (because saving is a flow variable and happens between time periods).

# Where does the loop start and stop? Part 5 starts an economy at a steady state and changes one parameter. What starting capital does that require, and how will you compute it?

The loop starts at:

k* = ( s·A / (n + δ) ) ^ ( 1 / (1 − α) )
k* = (0.15 · 1 / (0.002 + 0.05) ) ^ ( 1 / (1 − (1/3)) )
k*i = (0.15/0.052)^1.5 = 4.8993

The loop will run from t = 0 to T - 1 (up until the year before the country switches as in Part 5)

The loop will then use the recurrence to move the economy forward

k_t+1 = (k_t + sy_t - δk_t)/(n + 1), at this point Δk = sf(k) - (δ + n)k

# Pseudocode of the loop

// Initialization: k has length T + 1; flows (y, c) have length T
SET k[0] = k_start

// Loop starts at t = 0 and stops at t = T - 1
FOR t FROM 0 TO T - 1:
    
    // 1. Determine saving rate for year t
    IF t < t_switch THEN
        s = 0.15
    ELSE
        s = 0.50
    END IF

    // 2. Compute flows during year t
    y[t] = A * (k[t] ^ alpha)
    c[t] = (1 - s) * y[t]

    // 3. Update capital per worker for year t + 1
    k[t + 1] = (s * y[t] + (1 - δ) * k[t]) / (1 + n)

END FOR

For part 5, the country switches its savings rate sometime later, hence the use of if statements, but parts 1-4 don't need that.

### Verification:

The verification plan. For each check you intend to run: what could be wrong, what number theory says you should see, and what counts as a fail.

Write these in project5_verify.py, self-contained. For each check, your journey says what you are testing, what value you expect and where that expectation comes from, and what would count as a failure. The expectation must come from somewhere other than the code being tested.

1. Closed-form check. Your iterated k* must match the formula for every saving rate in Part 3, to tolerance.

What is being tested: convergence and accuracy within tolerance of the steady-state outcome

Expected value: k* = ( s·A / (n + δ) ) ^ ( 1 / (1 − α) ). In the steady-state the equilibrium occurs when k_t+1 = k_t which implies that savings and break-even investment are equal.

Pass: If the difference between k*iterated - k*formula < 1E-6 for all s in {0.052, 0.15, 0.25, 1/3, 0.50, 0.80}.

Fail: If k*iterated - k*formula >= 1E-6 or the loop has exceeded the iteration cap of 100,000.

2. Steady-state condition. At each k*, s·y* = (n + δ)·k*.

What is being tested: That break-even investment = savings at any steady state k*.

Expected value: s·y* = (n + δ)·k* (Δk = 0 in the steady state)

Pass: If |s·y* - (n + δ)·k*| < 1E-6

Fail: If the absolute difference >= 1E-6

3. Accounting identity. Over any run, K_T − K₀ = Σ saving − Σ depreciation.

What is being tested: the change in capital between time T and the initial amount is equal to the sum of all previous (T-1) savings accumulated minus all previous (T-1) depreications accumulated.

Expected Value: K_T − K₀ = Σ saving − Σ depreciation. (Savings increase the capital stock. Depreciations decrease the capital stock. The change in capital stock comes from accumulated savings minus accumulated depreciations).

Pass: If |K_T − K₀ - (Σ saving − Σ depreciation) | < 1E-6

Fail: If the absolute difference >= 1E-6

4. Two ways to step. Dividing K_next by L_next must equal the per-worker step (k + s·f(k) − δ·k)/(1 + n), every year.

What is being tested: Equivalence between updating aggregate variables K and L, and the capital per worker, k_t.

Expected Value: (K_t+1/L_t+1) = k_t+1 = (sY_t + (1-δ)k_t)/(n+1) (This is derived from the Cobb-Douglas production function)

Pass: If |(K_t+1/L_t+1) - ((sY_t + (1-δ)k_t)/(n+1))| < 1E-6 at every iteration

Fail: If the absolute difference >= 1E-6 at any iteration.

5. Golden Rule. The saving rate that maximizes c* in your sweep must land on α, to the resolution of your grid.

What is being tested: Capability of finding the savings rate s_gold that maximizes stateady-state consumption per worker, c*.

Expected Value: s_gold = α (Derived from Cobb-Douglas production function)

Pass: Grid search over s in (0,1) to identify the s that maximizes consumption per worker c*, is within 1E-6 of α.

Fail: c* found lands outside α + or - 1E-6.

6. Termination. At α = 1 your steady-state finder must report failure — an iteration cap, or a collapse to zero — and never a converged number.

What is being tested: handling a situation where no steady state exists

Expected value: converged = False, k* = None

When α = 1, the production function becomes AK, which does not have diminishing marginal product of capital (a violation of an assumption of the Solow-Swan Model).

Pass: The steady-state algorithm returns converged = False and k* = None.

Fail: The algorithm returns converged = True or some finite value for k*.

7. Newton-Raphson Root Check

What is being tested: Whether the k* found by Newton-Raphson is an actual root of the steady-state equation.

Expected value: The difference between k* NR and k* closed form is 0 (within a tolerance of 1E-6)

Pass: g(k*) = |sAk*^α - (n + δ)k*| < 1E-6
Fail: k* is not positive or |g(k*)| >= 1E-6

8. Consumption at the switch. When the country switches from 15% to 1/3 (or 50%), consumption in year 0 must drop to exactly (1 − s_new)·y*_old.

What is being tested: That the Part 5 transition starts from the old steady state and that only the saving rate changes on the day of the switch.

Expected value: c_0 = (1 − s_new)·y*_old, where y*_old = f(k*_old) and k*_old = (0.15/0.052)^1.5 = 4.8993. On the day of the switch capital hasn't moved yet, so income is still y*_old; only the share that gets eaten changes. This gives c_0 = 1.1323 for s = 1/3 and c_0 = 0.8492 for s = 0.50, both below the old c* = 1.4437.

Pass: If |c_0 − (1 − s_new)·y*_old| < 1E-6 and c_0 < c*_old for both s = 1/3 and s = 0.50

Fail: If the absolute difference >= 1E-6, or c_0 is not below the old level

### Part 1 — Build the economy and step it forward

# 1. Write the production function and a function that steps the economy forward from its aggregates — K, L, Y — for a given number of years and saving rate, returning the paths (Part 3 of the async material: a function returning a dictionary of arrays is a good shape).

Y_t = AK_t^αL_t^(1-α)
y_t = Y_t/L_t = A(K_t/L_t)^α = Ak_t^α

The function that steps the economy forward will take (K_0, L_0), the saving rate (s), and total years (T). It will step the economy forward from t = 0 to T = T - 1 incrementing by one year in each iteration.

Some other important formulas:

S_t = sY_t (Total Savings)
D_t = δK_t (Total Depreciation)
C_t = (1-s)Y_t = Y_t - S_t (Total Consumption)
K_t+1 = K_t + S_t - D_t (Capital Stock in Next Period)
L_t+1 = (1+n)L_t (Labor in Next Period)
k_t = K_t/L_t (Capital Per Worker)
y_t = Y_t/L_t (Output Per Worker)
c_t = C_t/L_t = (1-s)y_t (Consumption Per Worker)

k_t+1 = (sy_t + (1-δ)k_t)/(n+1) <-- The recurrence relation

The function will return a dictionary of arrays. Dict = {K : [K_0 ... K_T], L : [L_0 ... L_T], Y : [Y_0 ... Y_T], S : [S_0 ... S_T-1], D : [D_0 ... D_T-1], k : [k_0 ... k_T], y : [y_0 ... y_T], c : [c_0 ... c_T]}


# 2. Run it for 100 years at s = 15%. Report K, L, Y, k, y, and c in years 0, 1, 10, 50, and 100.

Output from project5.py (s = 15%, K_0 = L_0 = 100):

| Year | K | L | Y | k | y | c |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 100.0000 | 100.0000 | 100.0000 | 1.0000 | 1.0000 | 0.8500 |
| 1 | 110.0000 | 100.2000 | 103.3656 | 1.0978 | 1.0316 | 0.8769 |
| 10 | 197.6444 | 102.0181 | 127.1783 | 1.9373 | 1.2466 | 1.0596 |
| 50 | 452.0485 | 110.5061 | 176.7336 | 4.0907 | 1.5993 | 1.3594 |
| 100 | 580.8654 | 122.1159 | 205.3714 | 4.7567 | 1.6818 | 1.4295 |


# 3. Check the accounting identity: over the whole run, the change in the capital stock must equal total saving minus total depreciation, exactly. This check comes from what the model means, not from your code.

ΔK = sum(S_t from 0 to t - 1) - sum(D_t from 0 to t - 1) must hold at the beginning of each iteration.

Read your update block as sentences: this year’s saving comes from this year’s income; next year’s capital is this year’s plus saving minus wear. Every right-hand side is this year; every left-hand side is next year.

Output from project5.py (accounting identity, s = 15%, T = 100):

| K_T − K_0 | Σ saving − Σ depreciation | Max gap over every year | Result |
|---:|---:|---:|:---:|
| 480.8653874050 | 480.8653874050 | 6.82e-13 | PASS |


### Part 2 — Where does it settle?

# Find the steady state the way the async Part 2 taught: keep stepping k forward until the change is smaller than a tolerance, with an iteration cap. Your function must return how it stopped — settled, or gave up — not just a number. Part 6 depends on this.

Be sure that if converged, it returns whether it coverged due to being within the tolerance or exceeding the iteration cap. If it does not converge, be sure to return a message stating that the algorithm did not converge.

# At your steady state, confirm s·y* = (n + δ)·k*. Report k*, y*, c*, and how many years the economy took to get within 1% of k* from k_0 = 1.

Display these results in a table.

Output from project5.py (s = 15%, stepping forward from k_0 = 1; converged after 605 iterations):

| k* | y* | c* | s·y* | (n + δ)·k* | \|s·y* − (n + δ)·k*\| | Years to within 1% of k* |
|---:|---:|---:|---:|---:|---:|---:|
| 4.899276 | 1.698416 | 1.443653 | 0.254762 | 0.254762 | 9.42e-11 | 131 |


# Finding the steady state using the Newton-Raphson Algorithm (by hand)

g(k) = s·f(k) − (n+δ)·k = 0
g'(k) = sf'(k) - n - δ
f(k) = Ak^α, f'(k) = αAk^(α-1)

Here is the pseudocode for the algorithm copied over from my Project 4.

FUNCTION f(k):
    RETURN s * f(k) - (n + delta) * k
END FUNCTION

FUNCTION df(k):
    RETURN s * df(k) - n - delta
END FUNCTION

FUNCTION newton_raphson(f, df, x0, tol=1e-6, max_iter=100_000):
    x = x0
    FOR iter FROM 1 TO max_iter:
        // Check domain constraint (x > 0 for non-positive values)
        IF x <= 0 THEN
            RETURN {
                "status": "left_domain",
                "root": None,
                "iterations": iter
            }
        END IF

        y = f(x)
        dy = df(x)

        // Check for flat derivative (division by near-zero)
        IF abs(dy) < 1e-12 THEN
            RETURN {
                "status": "flat_derivative",
                "root": x,
                "iterations": iter
            }
        END IF

        // Newton step
        x_next = x - y / dy

        // Check convergence criterion
        IF abs(x_next - x) < tol OR abs(y) < tol THEN
            RETURN {
                "status": "converged",
                "root": x_next,
                "iterations": iter
            }
        END IF

        x = x_next
    END FOR

    // Hit iteration cap
    RETURN {
        "status": "hit_max_iter",
        "root": x,
        "iterations": max_iter
    }
END FUNCTION

# Compare all three results of k* (closed form, stepping forward, and Newton-Raphson) given above. They must agree.

Display the comparisons in a table.

Output from project5.py (s = 15%):

| Method | Status | k* | Iterations | \|k* − closed form\| |
|:---|:---|---:|---:|---:|
| Closed form | exact | 4.8992756285 | 0 | 0.00e+00 |
| Stepping forward | converged | 4.8992756258 | 605 | 2.72e-09 |
| Newton-Raphson | converged | 4.8992756285 | 6 | 0.00e+00 |

All three agree to within 1e-6.


### Part 3 — A dictionary of saving rates

# Run the model for s = 15%, 25%, 1/3, 50%, and at least one more value you choose. Store the results in a dictionary keyed by scenario name.

I choose s = 0.052 and s = 0.80 as the additional savings rates to analyze.

Since A = 1, n + δ = 0.052, α = 1/3:

k*(s) = (s/0.052)^1.5
k*(0.052) = (0.052/0.052)^1.5 = 1.0000
k*(0.15) = (0.15/0.052)^1.5 = 4.8993
k*(0.25) = (0.25/0.052)^1.5 = 10.5416
k*(1/3) = ((1/3)/0.052)^1.5 = 16.2298
k*(0.50) = (0.50/0.052)^1.5 = 29.8160
k*(0.80) = (0.80/0.052)^1.5 = 60.3434

y*(s) = Ak*^α = k*^(1/3)
y*(0.052) = (1.000)^(1/3) = 1.0000
y*(0.15) = (4.8993)^(1/3) = 1.6984
y*(0.25) = (10.5416)^(1/3) = 2.1926
y*(1/3) = (16.2298)^(1/3) = 2.5318
y*(0.50) = (29.8160)^(1/3) = 3.1009
y*(0.80) = (60.3434)^(1/3) = 3.9223

i*(s) = sy* = (n + δ)k* = 0.052k*
i*(0.052) = (0.052)(1.0000) = 0.0520
i*(0.15) = (0.052)(4.8993) = 0.2548
i*(0.25) = (0.052)(10.5416) = 0.5482
i*(1/3) = (0.052)(16.2298) = 0.8439
i*(0.50) = (0.052)(29.8160) = 1.5504
i*(0.80) = (0.052)(60.3434) = 3.1379

c*(s) = (1-s)y*
c*(0.052) = (1-0.052)(1.0000) = 0.9480
c*(0.15) = (1-0.15)(1.6984) = 1.4437
c*(0.25) = (1-0.25)(2.1926) = 1.6445
c*(1/3) = (1-(1/3))(2.5318) = 1.6879
c*(0.50) = (1-0.50)(3.1009) = 1.5504
c*(0.80) = (1-0.80)(3.9223) = 0.7845

# Build a table: for each s, the steady-state k*, y*, c*, investment per worker, and years to converge.

# Predict the table before you print it. Then look at the y* column and the c* column and say, in one sentence, what is different about them.

Output from project5.py (iterated from k_0 = 1; "years to 1%" is the first year the path from K_0 = L_0 = 100 is within 1% of k*):

| Scenario | k* | y* | c* | i* = s·y* | Iterations to tolerance | Years to within 1% | \|k* − closed form\| |
|:---|---:|---:|---:|---:|---:|---:|---:|
| s = 5.2% | 1.0000 | 1.0000 | 0.9480 | 0.0520 | 1 | 0 | 1.1e-16 |
| s = 15% | 4.8993 | 1.6984 | 1.4437 | 0.2548 | 605 | 131 | 2.7e-09 |
| s = 25% | 10.5416 | 2.1926 | 1.6445 | 0.5482 | 632 | 137 | 2.8e-09 |
| s = 1/3 | 16.2298 | 2.5318 | 1.6879 | 0.8439 | 646 | 138 | 2.8e-09 |
| s = 50% | 29.8160 | 3.1009 | 1.5504 | 1.5504 | 665 | 140 | 2.8e-09 |
| s = 80% | 60.3434 | 3.9223 | 0.7845 | 3.1379 | 687 | 142 | 2.7e-09 |

What I notice is that y* rises anytime s increases, but c* rises until s = 1/3, and then decreases for any s = 0.50 and s = 0.80, because they're both greater than 1/3.

### Part 4 — Pictures

# The Solow diagram. On one set of axes against k, plot saving per worker s·f(k) and break-even investment (n + δ)·k. Mark where they cross. This is the picture from async Part 4 §5 with the axes relabeled: the steady state is where the curve meets the line.

The plot should have k today on the horizontal axis and k tomorrow on the vertical axis. Show sf(k) = (n + δ)·k in blue, the iteration path to convergence in red, and the 45 degree line in black. Where they cross mark it with a solid black dot and label the k* value.

Also make a plot of sf(k) in blue and (n + δ)·k in red and look at label the intersection. For this plot, label the horizontal axis as capital per worker (k) and the vertical axis as investment/break-even investment.

Make another plot of f(k*) and (n + δ)·k* and visually draw out the c* as the difference between these curves to show where consumption per worker is maximized. Label the horiontal axis as steady state capital per worker and the vertical axis as steady-state output per worker.

Finally, make another plot proving that at the Golden Rule Steady State s = α, and that c* is a maximum. Any s below or above α produces a c < c*.

# Consumption against the saving rate. Sweep s from 0.02 to 0.98, compute c* for each, and plot it. Mark the maximum. Compare where it falls to the Golden Rule result given above.

Use a grid search where s is in the interval [0.02 to 0.98] and s increases by 0.02 in each iteration. On the same plot label the Golden Rule Steady State (where s = α).

Output from project5.py:

| | s | c* |
|:---|---:|---:|
| Grid maximum | 0.34 | 1.687647 |
| Golden Rule (s = α) | 0.333333 | 1.687899 |

\|s_max − α\| = 0.0067, within half the grid step (0.01).


### Part 5 — The transition: a country that changes its mind

The steady states in Part 3 compare economies that have always saved at a given rate. That is not what the advisor is proposing. The country is at the 15% steady state today, and tomorrow it will save 1/3.

# Compute the 15% steady state. Start a new run there — K₀ = k*·L₀ — with s = 1/3, and run 200 years.

At s = 0.15, k* = 4.8993, y* = 1.6984, i* = 0.2548, and c* = 1.4437

Start the new run of the steady-state algorithm from K_0 = (4.8993)(100) = 489.93 with s = 1/3. Starting at k_0 = 4.8993, I expect c_0 to jump to (1-1/3)(1.6984) = 1.1323. Therefore between today and tomorrow I expect an initial drop in consumption, since the savings rate increases. Over time, however, consumption per worker should increase as output per worker increases. Additionally because s = α = 1/3, I expect the new steady state to be at the Golden Rule level where c* is maximized.

# Plot consumption per worker over time, with a horizontal line at the old level. Report: consumption in year 0; the first year it exceeds the old level; and its value in year 200.

Report these points on the graph and label them. Make consumption per worker over time in blue and the horizontal line at the old level in black.

# Repeat for the advisor’s 50%. Report the same three numbers. Then answer: is there any year in which the 50% country consumes more than the 1/3 country?

When the savings rate jumps to 0.50, i expect c_0 to jump to (1-0.50)(1.6984) = 0.8492. I predict a further initial drop in consumption per worker. Since s = 0.50 > α = 1/3, I expect consumption per worker to decrease once k gets larger than k*gold, because consumption per worker is no longer at the maximum.

There is no year in which the 50% country consumers more than the 1/3 country, because the 50% country experienced a sharper initial decrease in consumption per worker, meaning it will take longer to recover to its previous levels. Additionally The 1/3 country settles at k*gold while, the 50% country settles past the Golden Rule level meaning long-run consumption per worker will still be lower.

Output from project5.py (both runs start at the 15% steady state, k* = 4.8993, old c* = 1.4437):

| Switch to | c in year 0 | First year c > old level | c in year 200 |
|:---|---:|---:|---:|
| s = 1/3 | 1.1323 | 21 | 1.6875 |
| s = 50% | 0.8492 | 48 | 1.5500 |

The code confirms that the 50% country never consumes more than the 1/3 country in any of the 201 years.


# Growth, or level? Along any of your paths, compute the year-on-year growth rate of y and report it in years 1, 10, 50, and 100. Then let technology grow: multiply A by 1.02 each year, run s = 15% and s = 50% for 300 years, and report each economy’s growth rate in year 300 and its income in year 300.

The year-on-year growth rate of y is (y_t+1 - y_t)/y_t x 100%
A_t+1 = 1.02A_t (technology grows at rate 2% each year)

Output from project5.py (growth rate of y along each path, A constant):

| Path | Year 1 (%) | Year 10 (%) | Year 50 (%) | Year 100 (%) |
|:---|---:|---:|---:|---:|
| Part 1: s = 15% from k = 1 | 3.15928 | 1.55747 | 0.22947 | 0.03565 |
| Part 5: switch to 1/3 | 2.07110 | 1.14798 | 0.18882 | 0.02984 |
| Part 5: switch to 50% | 3.88360 | 1.78383 | 0.24851 | 0.03830 |

Output from project5.py (A grows 2% a year, K_0 = L_0 = 100, 300 years):

| Saving rate | Growth rate of y in year 300 (%) | y in year 300 |
|:---|---:|---:|
| s = 15% | 3.01495 | 10015.2343 |
| s = 50% | 3.01495 | 18285.2321 |

Both match the balanced-growth rate from theory, (1.02)^(1/(1−α)) − 1 = 3.01495%. The 50% economy's income is 1.8257 times the 15% economy's.


### Part 6 — Break it

Keep everything — same code, same parameters — and set α = 1. Labor’s exponent becomes zero; each unit of capital now adds as much output as the one before, however much there already is. Run Part 2’s steady-state finder at s = 15% and at s = 4%. Report what it returns each time.

Output from project5.py (α = 1, starting from k_0 = 1):

| s | Status | k* | Iterations |
|---:|:---|:---|---:|
| 0.15 | diverged | None | 7403 |
| 0.04 | collapsed | None | 1529 |



Try the closed form at α = 1. Then draw Part 4’s Solow diagram for α = 1.

# Your steady-state function must not return a number here and call it a steady state. Say what it should return, and make it do so. In your journey, explain what the picture shows — and what it says about why a steady state existed in the first place.

When α = 1, the production function becomes AK^1L^0 = AK. In per worker terms this is f(k) = Ak. This violates the assumption of diminishing marginal product of capital. (f'(k) = A, but f''(k) = 0).

The steady state condition occurs when sf(k) = (n + δ)k:

sAk = (n + δ)k
sA = n + δ (There is no unique k* that will satisfy this. If sA > n + δ, the country will grow forever)
k* = ( s·A / (n + δ) ) ^ ( 1 / (1 − α) )
1 / (1 − α) = 1/(1-1) = 1/0
We can't divide by 0, so this entire expression is undefined.

### AI-Interaction

I used Claude less in this project compared to previous projects. Before writing any code, I did the Planning of all parts and verifications myself. This included the pseudocode for the recurrence loop with the saving-rate switch, the Newton-Raphson setup for g(k) came from project 4 and was modified, and the Part 3 predictions for k*, y*, i* and c* at every saving rate. I then gave Claude the journey and had it implement Planning and Parts 1–6 in project5.py. When the code printed the Part 3 table next to my predictions, most of them didn't match, and I asked Claude why. It traced the misses to me rounding during intermediate calculations for my predictions.

Most of my back-and-forth with Claude was about how I wanted the plots to look. For the Part 4 phase diagram, the iteration path was hard to see, and I tried zooming in on the crossing, and a magnifier. I then decided that the graph was sloppy and it was better to just leave it as it originally was. I settled on starting the axes at k_0 = 1 and ending them just past k*. I had it put the two Part 5 growth-rate panels on the same scales and zoom both to the first 100 years, so they could be compared side by side. I also asked for the extra Part 4 plots I described in my journey (saving vs. break-even investment, c* as the gap between f(k*) and (n + δ)·k*, and a plot showing the Golden Rule maximum), and for the α = 1 phase diagram and Solow diagram in Part 6. I also had it copy the tables the code produced into my journey file. For the Verification section, I wrote the test, expected values, and pass/fail conditions for the checks myself, and had Claude implement them in project5_verify.py self-contained.

### Reflection

1. Is the advisor right? Answer for income and for consumption separately, with the numbers from Part 3. Where exactly is he right, and where is he wrong?

The advisor is right in terms of income. Income per worker will always increase when the savings rate increases. This was seen in our simulations when we moved from s = 0.15 to 1/3 to 0.50, y* moved from 1.6984 to 2.5318 to 3.1009 respectively.

The advisor is wrong in terms of consumption. Consumption per worker will initially decrease in the short-run and then will start to increase in the long-run, but may not reach its old levels if the savings rate pushes the economy to a k* > k*gold. It is only at k*gold where consumption per worker is greatest. Any savings rate greater than 1/3, reduced steady-state consumption. For example, at s = 1/3, c* = 1.6879, while at s = 0.50, steady-state consumption is 1.5504.

2. The Golden Rule, in words. Saving more raises income and can still lower consumption. Explain how, without a formula. What is the extra capital doing once s is above α?

Saving more creates more capital, which in turn increases output per worker. However, once s is above α, each additional unit of capital produces less additional output. This comes from diminishing marginal product of capital because when capital production is so high, each additional unit of capital contributes less and less to overall output, and thus less output to consume.

3. For whom, and when. Use Part 5. If you were 45 years old when the reform to 1/3 passed, would you ever be better off? What about the reform to 50%? Who is the advisor’s plan actually for?

If you are 45 years old when the savings rate rose to 1/3, your current consumption would drop from 1.4437 to 1.1323. It then takes 21 years for consumption to return to 1.4437, when you are 66 years old. Since by the time you are 66, you are probably retired or retiring, you will have a higher consumption for the remaining part of your life. If the savings rate instead rose to 50, consumption would drop lower to 0.8492 and take 48 years just to return to 1.4437. At this point you would be 93 years old, and even in the steady-state, your consumption would be lower than that in the s = 1/3 case. The advisor's plan is really for future generations, who will benefit from an economy with abundant capital, but at the expense of the current generation.

4. Level or rate. What happened to the growth rate along your paths? What did the technology run show about the two saving rates? Connect this to the lecture’s distinction between catching-up and cutting-edge growth.

The growth rate was initially very high, but decayed quickly. When s = 0.50, in year 1 growth is 3.88360%, but by year 50 it is 0.25% and by year 100 0.04%. As the economy aproaches its new steady state, the growth rate approaches 0%, for the case of no technological progress. When there is 2% technological growth each year (g = 2%), this means that even in the steady state we would expect 3.015% growth in each year, regardless of the savings rate. Higher savings increases the level of output per worker, but not its long-term growth rate. Capital accumulation represents catching-up growth which temorarily has a higher growth rate as an economy approaches its steady-state. Cutting-edge growth, or sustained long-term growth once the steady-state is reached can only be driving by technological accumulation (g).

5. Part 6. Your code was correct and returned nonsense. Whose fault is that? Name the assumption that held in Parts 1–5 and failed here, and say what the α = 1 diagram looks like and why that means no steady state.

It is the economist's fault, not the code. The code correctly followed the steady-state solver designed and used in parts 1-5. The core assumption that held in parts 1-5, but was violated in part 6 was diminishing marginal product of capital. If alpha < 1 this condition holds. If alpha >= 1, like in case 6, capital has constant or increasing marginal product of capital. When alpha = 1, the production function is linear. In the diagram, all lines originate from 0, but diverge away from each other and never cross at any positive k*, meaning that no positive steady state exists.

6. The tool. Your steady-state finder decides it is done when k stops changing. What can that test not tell you? (Hint: what did it report at α = 1 with s = 4%, and would you have believed it without the value?)

That test cannot tell you whether the economy converged to a steady state or collapsed to zero because savings each year cannot keep up with depreciation and population growth. When s = 0.04, it is smaller than n + δ = 0.052. This means that capital continuously will decay to zero and once we get within the tolerance range, the loop terminates. Without inspecting that k* = 0 because of continuous decay in capital growth, the algorithm cannot distinguish between an economy reaching its steady-state or a collapsing economy. To prevent the algorithm from returning a steady-state of k* = 0, I made sure that the word "collapsed" was returned with k* = None. For the s = 0.15 case, since 0.15 > 0.052, the economy will grow forever and I made sure that the algorithm returned "diverged."

# Reflecting on my original predictions:

# Will the country’s income per worker be higher in the long run?

Yes, anytime the savings rate increases, steady-state y* will always be higher because k* will also be higher. In Part 3, y* rose with every increase in s: from 1.6984 at s = 0.15 to 2.5318 at s = 1/3 to 3.1009 at s = 0.50, and up to 3.9223 at s = 0.80.

# Will its consumption per worker be higher in the long run? Is more saving always better, or is there a point where it stops helping?

It depends, on the savings rate and alpha. Consumption per worker is maximized when s = alpha. Any s < alpha means that we can increase s to increase c*. Any s > alpha, means that we can decrease s to increase c*. In Part 3, c* rose from 1.4437 at s = 0.15 to its peak of 1.6879 at s = 1/3, then fell to 1.5504 at s = 0.50 and 0.7845 at s = 0.80. The 0.02 grid search in Part 4 put the maximum at s = 0.34, the closest grid point to alpha = 1/3.

# When does anyone start to benefit — next year, or later?

Later. A higher savings rate reduces consumption today, but by investing in the future, income per worker can be higher which can lead to more consumption in future generations as the economy becomes more capital-rich. In Part 5, switching to s = 1/3 dropped consumption from 1.4437 to 1.1323, and it took 21 years to get back above the old level. Switching to s = 0.50 dropped it to 0.8492 and took 48 years.

# Will the country grow faster, or just end up at a higher level?

The country will just end up at a higher level. The growth rate is 0 in the steady state if there is no technological progress. If there is technological progress, the long run growth rate depends on the technological progress rate. In Part 5, without technology, growth after switching to s = 0.50 fell from 3.88% in year 1 to 0.25% in year 50 and 0.04% in year 100. With A growing 2% a year, both s = 0.15 and s = 0.50 grew at 3.015% in year 300. The 50% economy's income was higher (18,285 vs. 10,015), but its growth rate was the same.

All of my original predictions were correct before running any code.
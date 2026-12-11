"""
Project 5: Verification

Self-contained verification script -- does NOT import anything from
project5.py. The Solow model, the steady-state finder, and Newton-Raphson
are all retyped from scratch below, then the eight checks from the
Verification section of project5_journey.md are run against them:

  1. Closed-form check      -- iterated k* matches the k* formula
  2. Steady-state condition -- s*y* = (n+delta)*k* at every k*
  3. Accounting identity    -- K_T - K_0 = sum(saving) - sum(depreciation)
  4. Two ways to step       -- K_next/L_next equals the per-worker step
  5. Golden Rule            -- the c*-maximizing saving rate lands on alpha
  6. Termination            -- at alpha = 1 the finder reports failure
  7. Newton-Raphson root    -- NR's k* is a real root of g(k)
  8. Consumption at switch  -- c_0 = (1 - s_new) * y*_old

For each check this file states what is being tested, what value is
expected and where that expectation comes from (theory, not the code under
test), and what counts as a failure -- then runs it and reports PASS/FAIL.
"""

# section 1. import packages
import math          # isfinite, for spotting a diverging k
import sys           # exit status for the overall verdict
import numpy as np   # arrays for the simulated paths


# ---------------------------------------------------------------------------
# section 2. constants (same setup as project5.py, redefined independently
# here -- nothing in this file is imported from project5.py)
# ---------------------------------------------------------------------------

# Technology and production (journey Setup)
A = 1.0          # total factor productivity
ALPHA = 1 / 3    # capital's share of income

# Laws of motion (journey Setup)
DELTA = 0.05     # depreciation rate
N = 0.002        # population growth rate

# Starting aggregates (journey Setup): k_0 = K_0/L_0 = 1
K0 = 100.0  # starting capital stock
L0 = 100.0  # starting labor force

# The saving rates from Part 3 (the journey's Check 1 list)
SAVING_RATES = [0.052, 0.15, 0.25, 1 / 3, 0.50, 0.80]

# Steady-state finder settings: stop when |k_next - k| < FINDER_TOL, give up
# after MAX_ITER steps (the journey's iteration cap of 100,000).
FINDER_TOL = 1e-10
MAX_ITER = 100_000
COLLAPSE_FLOOR = 1e-8    # k below this counts as "collapsed to zero"
DIVERGE_CEILING = 1e300  # k above this (or inf/nan) counts as "diverged"

# Newton-Raphson settings. g(k) is concave, so a start to the right of the
# root converges without overshooting into k <= 0 (k* < 85 for any s <= 1).
NR_TOL = 1e-10  # stop once a step (or g itself) is smaller than this
NR_X0 = 200.0   # starting guess, to the right of every root

# Pass/fail tolerance used by every check (the journey's 1E-6)
CHECK_TOL = 1e-6

# Part 5 settings (the transition experiment)
S_BASE = 0.15     # the country's saving rate today
S_GOLDEN = 1 / 3  # the Golden Rule rate
S_ADVISOR = 0.50  # the advisor's proposal
T_PART5 = 200     # years in each Part 5 transition run


# ---------------------------------------------------------------------------
# section 3. the model, reimplemented independently of project5.py
# ---------------------------------------------------------------------------

def f(k, a=A, alpha=ALPHA):
    """Output per worker y = f(k) = A * k^alpha."""
    return a * k ** alpha  # Cobb-Douglas in per-worker form


def step_per_worker(k, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """One year of the per-worker recurrence:
    k_next = (k + s*f(k) - delta*k) / (1 + n)."""
    # This year's k, plus saving, minus wear -- spread over (1+n) times as many workers.
    return (k + s * f(k, a, alpha) - delta * k) / (1 + n)


def simulate_aggregates(K_0, L_0, s, T, a0=A, g_a=0.0, alpha=ALPHA, delta=DELTA, n=N):
    """Step the economy forward T years from its AGGREGATES (K, L, Y).
    Stocks K, L, A get T+1 entries (moments 0..T); flows Y, S, D get T
    entries (years 0..T-1). g_a lets technology grow: A_next = (1+g_a)*A."""
    K = np.empty(T + 1)       # capital stock at each moment 0..T
    L = np.empty(T + 1)       # labor force at each moment 0..T
    A_path = np.empty(T + 1)  # productivity at each moment 0..T
    Y = np.empty(T)           # output during year t
    S = np.empty(T)           # saving during year t
    D = np.empty(T)           # depreciation during year t
    K[0], L[0], A_path[0] = K_0, L_0, a0  # the starting moment

    for t in range(T):  # years 0..T-1
        # This year's flows, all from this year's stocks.
        Y[t] = A_path[t] * K[t] ** alpha * L[t] ** (1 - alpha)  # Y = A·K^α·L^(1−α)
        S[t] = s * Y[t]       # people save a share s of income
        D[t] = delta * K[t]   # capital wears out at rate δ
        # Next year's stocks.
        K[t + 1] = K[t] + S[t] - D[t]          # K_next = K + S − D
        L[t + 1] = (1 + n) * L[t]              # population grows at rate n
        A_path[t + 1] = (1 + g_a) * A_path[t]  # technology grows at rate g_a (0 unless set)

    # Return every path, keyed by name, so the checks can pick what they need.
    return {"K": K, "L": L, "A": A_path, "Y": Y, "S": S, "D": D}


def find_steady_state(s, k0=1.0, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """Step k forward until it stops moving. Returns how it stopped:
    converged (True/False), a status string, k_star (None on any failure),
    and the number of iterations used."""
    k = k0  # current capital per worker, starting from k_0
    for iteration in range(1, MAX_ITER + 1):
        k_next = step_per_worker(k, s, a, alpha, delta, n)  # one year forward

        if not math.isfinite(k_next) or k_next > DIVERGE_CEILING:
            # k growing without bound -- no steady state to report.
            return {"converged": False, "status": "diverged", "k_star": None,
                    "iterations": iteration}
        if k_next < COLLAPSE_FLOOR:
            # k shrinking to zero -- checked before convergence, since tiny
            # steps near zero would otherwise look like "settling".
            return {"converged": False, "status": "collapsed", "k_star": None,
                    "iterations": iteration}
        if abs(k_next - k) < FINDER_TOL:
            # k has stopped moving: this is the steady state.
            return {"converged": True, "status": "converged", "k_star": k_next,
                    "iterations": iteration}
        k = k_next  # not settled yet -- keep stepping

    # Ran out of iterations without settling.
    return {"converged": False, "status": "hit_max_iter", "k_star": None,
            "iterations": MAX_ITER}


def per_worker_paths(run, s):
    """Output and consumption per worker, year by year, from an aggregate run."""
    y = run["Y"] / run["L"][:-1]  # Y/L for years 0..T-1
    return y, (1 - s) * y         # y and c = (1-s)*y


def newton_raphson(func, dfunc, x0, tol=NR_TOL, max_iter=MAX_ITER):
    """Newton-Raphson from x0, retyped from the journey's pseudocode.
    Returns a status (left_domain / flat_derivative / converged /
    hit_max_iter), the root, and iterations used."""
    x = x0  # current iterate, starting from the initial guess
    for iteration in range(1, max_iter + 1):
        if x <= 0:
            # k^alpha is undefined for k <= 0.
            return {"status": "left_domain", "root": None, "iterations": iteration}
        y, dy = func(x), dfunc(x)  # the function and its slope at the current iterate
        if abs(dy) < 1e-12:
            # Flat tangent line -- the Newton step would divide by ~0.
            return {"status": "flat_derivative", "root": x, "iterations": iteration}
        x_next = x - y / dy  # follow the tangent line to zero
        if abs(x_next - x) < tol or abs(y) < tol:
            # The step barely moved, or g is already ~0: arrived at the root.
            return {"status": "converged", "root": x_next, "iterations": iteration}
        x = x_next  # otherwise step again from the new point
    # Never met the convergence test within max_iter steps.
    return {"status": "hit_max_iter", "root": x, "iterations": max_iter}


def g(k, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """Steady-state residual g(k) = s*A*k^alpha - (n+delta)*k: saving per
    worker minus break-even investment. Zero exactly at k*."""
    return s * a * k ** alpha - (n + delta) * k  # saving − break-even investment


def dg(k, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """g'(k) = s*alpha*A*k^(alpha-1) - (n+delta)."""
    return s * alpha * a * k ** (alpha - 1) - (n + delta)  # derivative of g in k


def k_star_formula(s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """The theory result given in the journey:
    k* = (s*A / (n+delta))^(1/(1-alpha))."""
    return (s * a / (n + delta)) ** (1 / (1 - alpha))  # solves s·A·k^α = (n+δ)·k for k


def c_star_formula(s):
    """Steady-state consumption from the formula: c* = (1-s) * A * k*(s)^alpha."""
    return (1 - s) * f(k_star_formula(s))  # what's left of y* after saving


# ---------------------------------------------------------------------------
# section 4. reporting helpers
# ---------------------------------------------------------------------------

def pass_fail(ok):
    """Uniform PASS/FAIL tag."""
    return "PASS" if ok else "FAIL"  # one word per result, used everywhere below


def describe(number, title, testing, expected, fail):
    """Print the header for one check: what it tests, what it expects (and
    where that comes from), and what counts as failure."""
    print(f"\n=== Check {number}: {title} ===")
    print(f"Testing:  {testing}")
    print(f"Expected: {expected}")
    print(f"Fail if:  {fail}")


# ---------------------------------------------------------------------------
# section 5. the eight checks
# ---------------------------------------------------------------------------

def check_closed_form():
    """Check 1. Iterate k* from k_0 = 1 for every Part 3 saving rate and
    compare it to the closed-form formula. The formula comes from setting
    k_next = k in the recurrence (theory), not from the stepping code."""
    describe(1, "closed-form check",
             "the iterated steady state converges to the right k* for every Part 3 s",
             "k* = (s·A/(n + δ))^(1/(1 − α)), from k_next = k (theory)",
             "|k*_iterated − k*_formula| >= 1e-6, or the 100,000-iteration cap is hit")
    all_ok = True  # stays True only if every saving rate passes
    for s in SAVING_RATES:
        result = find_steady_state(s)          # the code under test
        k_formula = k_star_formula(s)          # the independent expectation
        if result["converged"]:
            gap = abs(result["k_star"] - k_formula)  # how far the loop landed from theory
            ok = gap < CHECK_TOL                     # pass if within 1e-6
            print(f"  s = {s:.4f}: iterated k* = {result['k_star']:.8f}, "
                  f"formula = {k_formula:.8f}, gap = {gap:.2e}, "
                  f"{result['iterations']} iterations -> {pass_fail(ok)}")
        else:
            # Hitting the cap (or any failure) is itself a fail for this check.
            ok = False
            print(f"  s = {s:.4f}: finder did not converge ({result['status']}) -> FAIL")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_steady_state_condition():
    """Check 2. At each iterated k*, saving per worker must exactly cover
    break-even investment: s*y* = (n+delta)*k*. This is the definition of a
    steady state (delta_k = 0), not something the finder computes."""
    describe(2, "steady-state condition",
             "saving per worker equals break-even investment at every k*",
             "s·y* = (n + δ)·k*, because Δk = 0 at a steady state (definition)",
             "|s·y* − (n + δ)·k*| >= 1e-6 for any s")
    all_ok = True  # stays True only if every saving rate passes
    for s in SAVING_RATES:
        k_star = find_steady_state(s)["k_star"]  # the iterated steady state
        saving = s * f(k_star)            # s·y*
        breakeven = (N + DELTA) * k_star  # (n + δ)·k*
        gap = abs(saving - breakeven)     # should be ~0 if k* really is a steady state
        ok = gap < CHECK_TOL
        print(f"  s = {s:.4f}: s·y* = {saving:.8f}, (n+δ)·k* = {breakeven:.8f}, "
              f"gap = {gap:.2e} -> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_accounting_identity():
    """Check 3. Over any run, capital changes only through saving and wear,
    so K_T - K_0 must equal total saving minus total depreciation. Tested on
    every Part 3 saving rate (100 years from K_0 = L_0 = 100), the two Part 5
    transitions (200 years from the 15% steady state), and the two
    technology-growth runs (300 years, A growing 2% a year)."""
    describe(3, "accounting identity",
             "the aggregate update adds saving and subtracts depreciation, nothing else",
             "K_T − K_0 = Σ saving − Σ depreciation (what the model means)",
             "|(K_T − K_0) − (Σ S − Σ D)| >= 1e-6 for any run")
    k_base = k_star_formula(0.15)  # the Part 5 starting point
    # Every Part 3 saving rate, 100 years from K_0 = L_0 = 100 ...
    runs = [(f"s = {s:.4f}, 100 yrs", simulate_aggregates(K0, L0, s, 100)) for s in SAVING_RATES]
    # ... plus the Part 5 transitions and the technology-growth runs.
    runs += [
        ("15% steady state -> 1/3, 200 yrs", simulate_aggregates(k_base * L0, L0, 1 / 3, 200)),
        ("15% steady state -> 50%, 200 yrs", simulate_aggregates(k_base * L0, L0, 0.50, 200)),
        ("s = 15%, A +2%/yr, 300 yrs", simulate_aggregates(K0, L0, 0.15, 300, g_a=0.02)),
        ("s = 50%, A +2%/yr, 300 yrs", simulate_aggregates(K0, L0, 0.50, 300, g_a=0.02)),
    ]
    all_ok = True  # stays True only if every run passes
    for label, run in runs:
        change = run["K"][-1] - run["K"][0]    # K_T − K_0
        net = run["S"].sum() - run["D"].sum()  # Σ S − Σ D
        gap = abs(change - net)                # should be ~0 (only rounding error)
        ok = gap < CHECK_TOL
        print(f"  {label:34s}: K_T − K_0 = {change:.6f}, Σ S − Σ D = {net:.6f}, "
              f"gap = {gap:.2e} -> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_two_ways_to_step():
    """Check 4. Stepping the aggregates (K, L) and then dividing must give the
    same k as stepping per worker directly, every single year. Dividing
    K_next = K + s*Y - delta*K by L_next = (1+n)*L, with Y/L = f(k), gives
    k_next = (k + s*f(k) - delta*k)/(1+n) -- pure algebra, independent of
    either loop. (The journey writes s*Y_t; per worker that is s*y_t = s*f(k_t).)"""
    describe(4, "two ways to step",
             "the aggregate update and the per-worker recurrence agree every year",
             "K_next/L_next = (k + s·f(k) − δ·k)/(1 + n), by dividing the aggregate update by L_next",
             "|K_next/L_next − per-worker step| >= 1e-6 in any year")
    all_ok = True  # stays True only if every saving rate passes
    for s in SAVING_RATES:
        run = simulate_aggregates(K0, L0, s, 200)  # step the aggregates for 200 years
        k_agg = run["K"] / run["L"]  # k from the aggregates, years 0..T
        # Apply the per-worker step to each year's k and compare with next year's K/L.
        k_step = step_per_worker(k_agg[:-1], s)
        worst = float(np.max(np.abs(k_agg[1:] - k_step)))  # largest gap in any year
        ok = worst < CHECK_TOL  # every year must agree, so test the worst one
        print(f"  s = {s:.4f}: worst gap over 200 years = {worst:.2e} -> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_golden_rule():
    """Check 5. The saving rate that maximizes steady-state consumption must
    be alpha. The expectation comes from the Golden Rule result (theory):
    maximizing c* = f(k*) - (n+delta)*k* over k* gives f'(k) = n + delta,
    which with Cobb-Douglas happens exactly at s = alpha.

    Two searches:
      (a) the Part 4 sweep -- s = 0.02..0.98 in steps of 0.02, c* from the
          ITERATED steady state -- must land within half a grid step of alpha
          (the best a 0.02 grid can do).
      (b) the journey's 1e-6 criterion needs a finer search: start on a
          0.01 grid over (0, 1) and repeatedly re-grid around the best point,
          shrinking the step 10x each time, until the step is below 1e-8.
          c* here uses the k* formula, which Check 1 has already shown
          matches the iterated k*; the iterated k* carries ~1e-9 of error,
          which is larger than the differences in c* this close to the peak."""
    describe(5, "Golden Rule",
             "the grid search finds the saving rate that maximizes c*",
             "s_gold = α = 1/3 (Golden Rule: f'(k) = n + δ, theory)",
             "(a) Part 4 grid max more than half a step (0.01) from α; "
             "(b) refined search lands more than 1e-6 from α")

    # (a) Part 4's sweep, with c* from the iterated steady state.
    s_grid = np.round(np.arange(0.02, 0.98 + 1e-9, 0.02), 2)  # 0.02, 0.04, ..., 0.98
    c_grid = [(1 - s) * f(find_steady_state(s)["k_star"]) for s in s_grid]  # c* = (1−s)·f(k*)
    s_best_coarse = s_grid[int(np.argmax(c_grid))]  # saving rate with the highest c*
    gap_a = abs(s_best_coarse - ALPHA)              # distance from the Golden Rule
    ok_a = gap_a <= 0.01 + 1e-12  # half the 0.02 step (tiny slack for float rounding)
    print(f"  (a) 0.02 grid, iterated k*: best s = {s_best_coarse:.2f}, "
          f"|s − α| = {gap_a:.4f} (≤ 0.01) -> {pass_fail(ok_a)}")

    # (b) Refined grid search to the journey's 1e-6 criterion.
    lo, hi, step = 0.01, 0.99, 0.01  # first pass: the whole interval, step 0.01
    rounds = 0                       # how many grids were searched
    while step > 1e-8:
        grid = np.arange(lo, hi + step / 2, step)          # this round's grid
        best = grid[int(np.argmax(c_star_formula(grid)))]  # best saving rate on it
        # Re-grid one old step either side of the best point, 10x finer.
        lo, hi = max(best - step, 1e-9), min(best + step, 1 - 1e-9)
        final_step = step  # the finest step actually searched
        step /= 10
        rounds += 1
    gap_b = abs(best - ALPHA)   # distance from the Golden Rule
    ok_b = gap_b < CHECK_TOL    # the journey's 1e-6 criterion
    print(f"  (b) refined grid ({rounds} rounds, final step {final_step:.0e}): best s = {best:.10f}, "
          f"|s − α| = {gap_b:.2e} -> {pass_fail(ok_b)}")
    return ok_a and ok_b  # both searches must pass


def check_termination():
    """Check 6. With alpha = 1, f(k) = A*k has no diminishing returns and the
    recurrence is k_next = k*(1 + s*A - delta)/(1+n): k grows forever if
    s*A > n + delta and shrinks to zero if s*A < n + delta. Either way there
    is no positive steady state (theory), so the finder must say it failed."""
    describe(6, "termination at α = 1",
             "the steady-state finder refuses to report a number when none exists",
             "converged = False and k* = None (no steady state when f(k) = A·k)",
             "converged = True, or any number returned as k*")
    all_ok = True  # stays True only if both saving rates pass
    for s in [0.15, 0.04]:  # the journey's Part 6 rates: one above n+δ, one below
        result = find_steady_state(s, alpha=1.0)  # same finder, capital share set to 1
        ok = (not result["converged"]) and result["k_star"] is None  # must fail AND return no number
        print(f"  s = {s:.2f}: converged = {result['converged']}, status = {result['status']}, "
              f"k* = {result['k_star']}, {result['iterations']} iterations -> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_newton_root():
    """Check 7. Newton-Raphson's answer must be a genuine root of the
    steady-state equation g(k) = s*A*k^alpha - (n+delta)*k = 0 -- checked by
    plugging it back into g, which needs no knowledge of how NR got there --
    and must agree with the closed-form k*."""
    describe(7, "Newton-Raphson root check",
             "the k* Newton-Raphson returns is a real, positive root of g(k)",
             "g(k*) = 0 and k*_NR = k*_formula (the formula solves g(k) = 0 exactly)",
             "NR does not converge, k* <= 0, |g(k*)| >= 1e-6, or |k*_NR − k*_formula| >= 1e-6")
    all_ok = True  # stays True only if every saving rate passes
    for s in SAVING_RATES:
        # Solve g(k) = 0 for this s, starting to the right of the root.
        result = newton_raphson(lambda k: g(k, s), lambda k: dg(k, s), NR_X0)
        k_nr = result["root"]  # Newton-Raphson's answer (None if it left the domain)
        if result["status"] != "converged" or k_nr is None or k_nr <= 0:
            # No usable root: failed to converge, or not a positive capital level.
            ok = False
            print(f"  s = {s:.4f}: status = {result['status']}, root = {k_nr} -> FAIL")
        else:
            residual = abs(g(k_nr, s))           # plug back into g
            gap = abs(k_nr - k_star_formula(s))  # compare to the formula
            ok = residual < CHECK_TOL and gap < CHECK_TOL  # both must hold
            print(f"  s = {s:.4f}: k*_NR = {k_nr:.8f}, |g(k*)| = {residual:.2e}, "
                  f"|k*_NR − formula| = {gap:.2e}, {result['iterations']} iterations "
                  f"-> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_consumption_at_switch():
    """Check 8. On the day the country switches, capital hasn't moved yet --
    k_0 is still the old 15% steady state, so income is still y*_old. Only
    the share eaten changes, so consumption must drop to exactly
    (1 - s_new) * y*_old. The expectation uses only the k* formula and
    c = (1-s)*y, not the simulation."""
    describe(8, "consumption at the switch (Part 5)",
             "year-0 consumption after switching from 15% to 1/3 and to 50%",
             "c_0 = (1 − s_new)·y*_old, since k_0 = k*_old and only s changes (theory)",
             "|c_0 − (1 − s_new)·y*_old| >= 1e-6, or c_0 is not below the old c*")
    k_old = k_star_formula(S_BASE)   # the 15% steady state the runs start from
    y_old = f(k_old)                 # income at that steady state
    c_old = (1 - S_BASE) * y_old     # consumption before the switch
    all_ok = True  # stays True only if both switches pass
    for s_new in [S_GOLDEN, S_ADVISOR]:
        run = simulate_aggregates(k_old * L0, L0, s_new, T_PART5)  # K_0 = k*·L_0
        _, c = per_worker_paths(run, s_new)
        expected = (1 - s_new) * y_old          # the theory value
        gap = abs(c[0] - expected)              # simulated vs. theory
        ok = gap < CHECK_TOL and c[0] < c_old   # right value, and a genuine drop
        print(f"  s_new = {s_new:.4f}: c_0 = {c[0]:.8f}, expected = {expected:.8f}, "
              f"gap = {gap:.2e}, old c* = {c_old:.4f} -> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


# ---------------------------------------------------------------------------
# section 6. main
# ---------------------------------------------------------------------------

def main():
    # Run every check and collect its overall result.
    results = {
        "1. Closed-form check": check_closed_form(),
        "2. Steady-state condition": check_steady_state_condition(),
        "3. Accounting identity": check_accounting_identity(),
        "4. Two ways to step": check_two_ways_to_step(),
        "5. Golden Rule": check_golden_rule(),
        "6. Termination at α = 1": check_termination(),
        "7. Newton-Raphson root check": check_newton_root(),
        "8. Consumption at the switch": check_consumption_at_switch(),
    }

    # Summary: one line per check, then an overall verdict.
    print("\n=== Summary ===")
    for name, ok in results.items():
        print(f"  {name:30s} {pass_fail(ok)}")
    n_pass = sum(results.values())  # True counts as 1
    print(f"{n_pass}/{len(results)} checks passed.")

    # Non-zero exit status if anything failed, so a failure can't be missed.
    sys.exit(0 if n_pass == len(results) else 1)


if __name__ == "__main__":
    main()

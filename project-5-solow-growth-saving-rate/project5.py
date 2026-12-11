"""
Project 5, Planning through Part 5: Save more, get richer?

A country saves 15% of its income. An advisor says: raise it to 50% and
you'll be richer. This file builds the Solow growth model as a recurrence
-- this year's economy produces next year's -- and uses it to check the
advisor's claim on four fronts: long-run income, long-run consumption,
who benefits and when, and whether growth is faster or just the level
higher.

Planning implements the journey's pseudocode loop (per-worker, with a
saving-rate switch at t_switch) and computes the 15% steady state that
Part 5 starts from.

Part 1 builds the economy from its aggregates (K, L, Y), steps it forward
100 years at s = 15%, and checks the accounting identity
K_T - K_0 = sum(saving) - sum(depreciation).

Part 2 finds the steady state three ways -- iterating until k stops
moving, Newton-Raphson on s*f(k) - (n+delta)*k, and the closed form --
and confirms s*y* = (n+delta)*k*. The iterative finder reports HOW it
stopped, which matters at alpha = 1 where no steady state exists.

Part 3 runs a dictionary of saving rates and tabulates each steady state
against the journey's hand predictions.

Part 4 draws the Solow diagram, the k_t -> k_{t+1} phase diagram with the
iteration path, steady-state consumption against the saving rate, c* as
the gap between f(k*) and (n+delta)*k*, and dc*/ds changing sign at
s = alpha (the Golden Rule).

Part 5 starts a country at the 15% steady state and switches it to 1/3
and to 50%, tracks consumption through the transition, measures growth
rates along the path, and finally lets technology grow at 2% a year.

Part 6 sets alpha = 1: the finder reports failure at s = 15% and 4%
instead of a number, and Part 4's phase diagram and Solow diagram are
redrawn to show why -- the recurrence is a straight line steeper than 45
degrees, and saving per worker and break-even investment are both straight
lines through the origin that never cross again.
"""

# section 1. import packages
import math
import os
import numpy as np
import matplotlib.pyplot as plt

# set the working directory to the folder where this file is stored
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("figures", exist_ok=True)


# ---------------------------------------------------------------------------
# section 2. constants
# ---------------------------------------------------------------------------

# Technology and production (Setup)
A = 1.0          # total factor productivity
ALPHA = 1 / 3    # capital's share of income

# Laws of motion (Setup)
DELTA = 0.05     # depreciation rate
N = 0.002        # population growth rate

# Starting aggregates (Setup): capital per worker begins at K_0/L_0 = 1
K0 = 100.0
L0 = 100.0

# Saving rates: the country's current rate and the two proposals
S_BASE = 0.15
S_GOLDEN = ALPHA
S_ADVISOR = 0.50

# Steady-state finder settings (Part 2). The iteration stops when
# |k_next - k| < TOL; because the map contracts slowly (slope ~0.965 at k*),
# the remaining distance to k* is ~30x TOL, so TOL = 1e-10 keeps the
# iterated k* within ~1e-8 of the closed form -- well inside 1e-6.
TOL = 1e-10
MAX_ITER = 100_000
COLLAPSE_FLOOR = 1e-8    # k below this counts as "collapsed to zero"
DIVERGE_CEILING = 1e300  # k above this (or inf/nan) counts as "diverged"

# Newton-Raphson starting guess (Part 2). g(k) = s*f(k) - (n+delta)*k is
# concave, so starting to the RIGHT of the root makes every Newton step
# land between the root and the previous iterate -- no overshoot into
# k <= 0. Even s = 1 gives k* = (1/0.052)^1.5 ~ 84, so k = 200 is always
# to the right of the root.
NEWTON_X0 = 200.0

# Planning: years the pseudocode loop holds at 15% before switching to 50%
T_SWITCH = 50

# Part 1 reporting
T_PART1 = 100
REPORT_YEARS_PART1 = [0, 1, 10, 50, 100]

# Long enough for every saving rate's path to reach the 1% band around k*
T_LONG = 2000

# Part 3 scenarios: the four required rates plus two chosen in the journey
# (0.052 = n + delta, which puts k* exactly at the starting k = 1; and 0.80)
SAVING_RATES = {
    "s = 5.2%": 0.052,
    "s = 15%": 0.15,
    "s = 25%": 0.25,
    "s = 1/3": 1 / 3,
    "s = 50%": 0.50,
    "s = 80%": 0.80,
}

# The journey's hand-worked predictions for the Part 3 table (k*, y*, i*, c*),
# copied exactly as written in Part 3 so they print next to the computed values.
PREDICTIONS = {
    "s = 5.2%": {"k": 1.0000, "y": 1.0000, "i": 0.0520, "c": 0.9500},
    "s = 15%": {"k": 4.8962, "y": 1.6973, "i": 0.2546, "c": 1.4427},
    "s = 25%": {"k": 10.5348, "y": 2.1922, "i": 0.5478, "c": 1.6442},
    "s = 1/3": {"k": 16.2418, "y": 2.5326, "i": 0.8446, "c": 1.6884},
    "s = 50%": {"k": 29.8001, "y": 3.0999, "i": 1.5496, "c": 1.5500},
    "s = 80%": {"k": 60.3434, "y": 3.9223, "i": 3.1379, "c": 1.1003},
}

# Part 4 consumption sweep: s from 0.02 to 0.98 in steps of 0.02
S_SWEEP = np.round(np.arange(0.02, 0.98 + 1e-9, 0.02), 2)

# Part 5 transition
T_PART5 = 200
GROWTH_REPORT_YEARS = [1, 10, 50, 100]
T_TECH = 300
A_GROWTH = 0.02  # technology grows 2% a year in the last Part 5 experiment
# Balanced-growth rate of y with growing A: (1 + g_A)^(1/(1-alpha)) - 1
G_BALANCED = (1 + A_GROWTH) ** (1 / (1 - ALPHA)) - 1

# Part 6: alpha = 1 (no steady state)
ALPHA_ONE = 1.0
S_PART6 = [S_BASE, 0.04]  # 0.15 > n+δ: k grows forever; 0.04 < n+δ: k shrinks to zero
T_PHASE_ALPHA_ONE = 25    # years of iteration path to draw (k grows ~10%/yr)

# Plot colors
BLUE = "#4C72B0"
ORANGE = "#DD8452"
GREEN = "#55A868"
RED = "#C44E52"
PURPLE = "#8172B3"


# ---------------------------------------------------------------------------
# section 3. shared helpers -- tables and point labels
# ---------------------------------------------------------------------------

def print_table(rows, columns):
    """Print a bordered grid table. columns: list of (key, label, fmt, width)."""
    border = "+" + "+".join("-" * (w + 2) for _, _, _, w in columns) + "+"  # +---+---+ divider row
    header = "|" + "|".join(f" {label:^{w}} " for _, label, _, w in columns) + "|"  # centered column labels

    print(border)
    print(header)
    print(border)
    for row in rows:
        # Right-align each formatted value within its column width.
        line = "|" + "|".join(
            f" {fmt.format(row[key]):>{w}} " for key, _, fmt, w in columns
        ) + "|"
        print(line)
    print(border)


def label_point(ax, xy, text, xytext, fontsize=9, color="black", ha="left"):
    """Annotate a point with a white-backed text box and a thin connector
    line back to the point, so the label stays readable even where a
    curve passes behind it."""
    ax.annotate(
        text, xy=xy, xytext=xytext, textcoords="offset points",
        fontsize=fontsize, color=color, ha=ha,
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none", alpha=0.9),
        arrowprops=dict(arrowstyle="-", color="#888888", lw=0.8, shrinkA=2, shrinkB=6),
    )


def pass_fail(ok):
    """Uniform PASS/FAIL tag for every check this file prints."""
    return "PASS" if ok else "FAIL"


# ---------------------------------------------------------------------------
# section 4. the model's building blocks -- production, one step, closed form
# ---------------------------------------------------------------------------

def production(K, L, a=A, alpha=ALPHA):
    """Aggregate Cobb-Douglas output Y = A * K^alpha * L^(1-alpha)."""
    return a * K ** alpha * L ** (1 - alpha)


def f_per_worker(k, a=A, alpha=ALPHA):
    """Output per worker y = f(k) = A * k^alpha (Y/L with constant returns)."""
    return a * k ** alpha


def step_k(k, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """The per-worker recurrence: k_next = (s*f(k) + (1-delta)*k) / (1+n).
    Right-hand side is all this year; the result is next year."""
    return (s * f_per_worker(k, a, alpha) + (1 - delta) * k) / (1 + n)


def closed_form_k_star(s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """k* = (s*A / (n+delta))^(1/(1-alpha)) -- the theory result the
    journey gives as a known answer."""
    return (s * a / (n + delta)) ** (1 / (1 - alpha))


def c_star_closed_form(s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """c*(s) = (1-s) * A * k*(s)^alpha, with k*(s) from the closed form."""
    return (1 - s) * a * closed_form_k_star(s, a, alpha, delta, n) ** alpha


def steady_state_values(k_star, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """Everything else at a steady state, from k*: y*, c*, investment
    per worker s*y*, and break-even investment (n+delta)*k*."""
    y_star = f_per_worker(k_star, a, alpha)  # income per worker
    return {
        "k": k_star,
        "y": y_star,
        "c": (1 - s) * y_star,                  # consumption per worker
        "i": s * y_star,                        # saving = investment per worker
        "breakeven": (n + delta) * k_star,      # what's needed to hold k fixed
    }


# ---------------------------------------------------------------------------
# section 5. Planning -- the journey's pseudocode loop, with a saving switch
# ---------------------------------------------------------------------------

def planning_loop(k_start, T, t_switch, s_before=S_BASE, s_after=S_ADVISOR,
                  a=A, alpha=ALPHA, delta=DELTA, n=N):
    """Direct translation of the journey's pseudocode. k is a stock, so it
    gets T+1 entries (k[0] .. k[T]); y and c are flows during each year, so
    they get T entries (years 0 .. T-1). Saving is s_before for t < t_switch
    and s_after from t_switch on."""
    k = np.empty(T + 1)  # stock: T+1 moments
    y = np.empty(T)      # flow: T years
    c = np.empty(T)      # flow: T years
    k[0] = k_start       # the moment the run begins

    for t in range(T):  # t = 0 .. T-1
        # 1. saving rate in force this year
        s = s_before if t < t_switch else s_after

        # 2. this year's flows come from this year's capital
        y[t] = a * k[t] ** alpha
        c[t] = (1 - s) * y[t]

        # 3. next year's capital from this year's saving and wear
        k[t + 1] = (s * y[t] + (1 - delta) * k[t]) / (1 + n)

    return {"k": k, "y": y, "c": c}


# ---------------------------------------------------------------------------
# section 6. Part 1 -- build the economy and step it forward from aggregates
# ---------------------------------------------------------------------------

def simulate(K_0, L_0, s, T, a0=A, g_a=0.0, alpha=ALPHA, delta=DELTA, n=N):
    """Step the economy forward T years from its aggregates.

    Stocks (K, L, and A) are measured at moments 0..T, so they get T+1
    entries; Y, and the per-worker k, y, c derived from stocks, are also
    evaluated at every moment. Saving S and depreciation D are flows that
    happen BETWEEN moments, so they get T entries (years 0..T-1).

    g_a lets technology grow: A_{t+1} = (1 + g_a) * A_t (Part 5).
    """
    K = np.empty(T + 1)      # capital stock at each moment
    L = np.empty(T + 1)      # labor force at each moment
    A_path = np.empty(T + 1)  # productivity at each moment
    Y = np.empty(T + 1)      # output produced from that moment's K, L, A
    S = np.empty(T)          # saving during year t
    D = np.empty(T)          # depreciation during year t

    K[0], L[0], A_path[0] = K_0, L_0, a0  # starting moment

    for t in range(T):
        # This year's income, saving, and wear -- all from this year's stocks.
        Y[t] = production(K[t], L[t], A_path[t], alpha)
        S[t] = s * Y[t]
        D[t] = delta * K[t]

        # Next year's stocks.
        K[t + 1] = K[t] + S[t] - D[t]
        L[t + 1] = (1 + n) * L[t]
        A_path[t + 1] = (1 + g_a) * A_path[t]

    # Output at the final moment (no saving/depreciation after it is stored).
    Y[T] = production(K[T], L[T], A_path[T], alpha)

    # Per-worker versions of everything.
    k = K / L
    y = Y / L
    c = (1 - s) * y  # what people actually get to eat after saving

    return {"K": K, "L": L, "A": A_path, "Y": Y, "S": S, "D": D,
            "k": k, "y": y, "c": c, "s": s}


def accounting_identity_gap(run):
    """Largest |(K_t - K_0) - (sum S - sum D over years 0..t-1)| over every
    t in the run. Should be ~0: capital only changes through saving and
    wear, so this comes from what the model MEANS, not from the code."""
    delta_K = run["K"][1:] - run["K"][0]             # K_t - K_0 for t = 1..T
    net_saving = np.cumsum(run["S"]) - np.cumsum(run["D"])  # running sum of S - D
    return float(np.max(np.abs(delta_K - net_saving)))


# ---------------------------------------------------------------------------
# section 7. Part 2 -- where does it settle? three ways to find k*
# ---------------------------------------------------------------------------

def find_steady_state(s, k0=1.0, tol=TOL, max_iter=MAX_ITER,
                      a=A, alpha=ALPHA, delta=DELTA, n=N):
    """Keep stepping k forward until it stops moving. Returns how it
    stopped, not just a number:
      - "converged":    |k_next - k| < tol; k_star is the answer
      - "collapsed":    k fell below COLLAPSE_FLOOR (heading to zero)
      - "diverged":     k blew past DIVERGE_CEILING or became inf/nan
      - "hit_max_iter": ran out of iterations without settling
    Only "converged" returns a k_star; every failure returns None so a
    caller can never mistake a failure for an answer.
    """
    k = k0  # current capital per worker

    for iteration in range(1, max_iter + 1):
        k_next = step_k(k, s, a, alpha, delta, n)  # one year of the recurrence

        if not math.isfinite(k_next) or k_next > DIVERGE_CEILING:
            # k is growing without bound (e.g. alpha = 1: no diminishing returns).
            return {"status": "diverged", "k_star": None, "iterations": iteration}

        if k_next < COLLAPSE_FLOOR:
            # Checked BEFORE convergence: a k shrinking geometrically toward
            # zero eventually takes steps smaller than tol, and must not be
            # reported as a steady state.
            return {"status": "collapsed", "k_star": None, "iterations": iteration}

        if abs(k_next - k) < tol:
            # k has stopped moving -- this is the steady state.
            return {"status": "converged", "k_star": k_next, "iterations": iteration}

        k = k_next  # otherwise keep stepping

    # Never settled within the iteration cap.
    return {"status": "hit_max_iter", "k_star": None, "iterations": max_iter}


def newton_raphson(func, dfunc, x0, tol=TOL, max_iter=MAX_ITER):
    """Newton-Raphson on func with derivative dfunc, starting at x0 (carried
    over from Project 4). Returns how it stopped:
      - "left_domain":     iterate stepped to x <= 0 (k^alpha undefined)
      - "flat_derivative": derivative went to ~0 (would divide by it)
      - "converged":       step size or function value below tol
      - "hit_max_iter":    ran out of iterations
    plus "history": every iterate x_0, x_1, ... (used to plot the steps).
    """
    x = x0  # current iterate
    history = [x0]  # every iterate visited, starting guess first

    for iteration in range(1, max_iter + 1):
        if x <= 0:
            # Capital per worker must be positive; k^alpha is undefined below 0.
            return {"status": "left_domain", "root": None, "iterations": iteration,
                    "history": history}

        y = func(x)    # g at the current iterate
        dy = dfunc(x)  # g' there, needed for the Newton step

        if abs(dy) < 1e-12:
            # Tangent line is flat -- no usable step.
            return {"status": "flat_derivative", "root": x, "iterations": iteration,
                    "history": history}

        x_next = x - y / dy  # follow the tangent line to its root
        history.append(x_next)

        if abs(x_next - x) < tol or abs(y) < tol:
            return {"status": "converged", "root": x_next, "iterations": iteration,
                    "history": history}

        x = x_next

    return {"status": "hit_max_iter", "root": x, "iterations": max_iter, "history": history}


def steady_state_residual(k, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """g(k) = s*f(k) - (n+delta)*k: saving minus break-even. Zero at k*."""
    return s * f_per_worker(k, a, alpha) - (n + delta) * k


def steady_state_residual_slope(k, s, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """g'(k) = s*alpha*A*k^(alpha-1) - (n+delta)."""
    return s * alpha * a * k ** (alpha - 1) - (n + delta)


def newton_steady_state(s, x0=NEWTON_X0, a=A, alpha=ALPHA, delta=DELTA, n=N):
    """Solve g(k) = s*f(k) - (n+delta)*k = 0 with Newton-Raphson."""
    return newton_raphson(lambda k: steady_state_residual(k, s, a, alpha, delta, n),
                          lambda k: steady_state_residual_slope(k, s, a, alpha, delta, n),
                          x0)


def years_to_within(k_path, k_star, frac=0.01):
    """First year t at which k_t is within frac (default 1%) of k*.
    Returns None if the path never gets there."""
    within = np.abs(k_path - k_star) <= frac * k_star  # True for years inside the band
    hits = np.nonzero(within)[0]  # indices of those years
    return int(hits[0]) if hits.size else None


# ---------------------------------------------------------------------------
# section 8. Part 3 -- a dictionary of saving rates
# ---------------------------------------------------------------------------

def run_scenarios(saving_rates, T=T_LONG):
    """For each named saving rate: the steady state (iterated from k = 1),
    its closed-form counterpart, a T-year path from K0/L0 (long enough for
    slow cases to settle), and the years it takes that path to get within
    1% of k*. Keyed by scenario name."""
    scenarios = {}
    for name, s in saving_rates.items():
        ss = find_steady_state(s)  # iterated steady state from k_0 = 1
        path = simulate(K0, L0, s, T)  # the economy's actual path from K_0, L_0
        scenarios[name] = {
            "s": s,
            "steady_state": ss,
            "values": steady_state_values(ss["k_star"], s),
            "closed_form_k": closed_form_k_star(s),
            "path": path,
            "years_to_1pct": years_to_within(path["k"], ss["k_star"]),
        }
    return scenarios


# ---------------------------------------------------------------------------
# section 9. Part 4 -- pictures
# ---------------------------------------------------------------------------

def plot_solow_diagram_rates(saving_rates, out_path):
    """The Solow diagram for several saving rates on one set of axes: one
    break-even line (n+delta)*k in red, and a saving-per-worker curve s*f(k)
    for each rate. Each curve meets the line at its own steady state, so the
    picture shows k* moving right as s rises."""
    k_max = 1.15 * max(closed_form_k_star(s) for s in saving_rates.values())  # past the largest k*
    k_grid = np.linspace(0, k_max, 500)
    colors = [BLUE, GREEN, PURPLE]  # one per saving rate; red stays reserved for break-even

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.plot(k_grid, (N + DELTA) * k_grid, color=RED, linewidth=2,
            label="break-even investment (n + δ)·k")

    # Label offsets chosen so each k* label sits clear of the curves around it.
    offsets = [(10, -35), (-25, 30), (-45, 25)]
    for (label, s), color, offset in zip(saving_rates.items(), colors, offsets):
        ax.plot(k_grid, s * f_per_worker(k_grid), color=color, linewidth=2,
                label=f"saving per worker s·f(k), {label}")
        k_star = closed_form_k_star(s)   # where this curve meets break-even
        i_star = (N + DELTA) * k_star    # investment per worker at that point
        ax.scatter([k_star], [i_star], color="black", s=35, zorder=5)
        label_point(ax, (k_star, i_star), f"k* = {k_star:.4f}", offset)

    ax.set_xlim(0, k_max)
    ax.set_ylim(0, None)
    ax.set_xlabel("capital per worker (k)")
    ax.set_ylabel("investment / break-even investment")
    ax.set_title("Solow diagram: higher saving moves the steady state right")
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_solow_diagram(s, out_path):
    """The Solow diagram in the journey's colors: saving per worker s*f(k)
    in blue, break-even investment (n+delta)*k in red, and their
    intersection (the steady state) marked and labeled."""
    k_star = closed_form_k_star(s)
    i_star = (N + DELTA) * k_star  # investment per worker at the crossing
    k_grid = np.linspace(0, 2.5 * k_star, 500)  # past k* so the line visibly overtakes the curve

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.plot(k_grid, s * f_per_worker(k_grid), color=BLUE, linewidth=2,
            label=f"saving per worker s·f(k), s = {s:.0%}")
    ax.plot(k_grid, (N + DELTA) * k_grid, color=RED, linewidth=2,
            label=f"break-even investment (n + δ)·k = {N + DELTA:.3f}·k")
    ax.scatter([k_star], [i_star], color="black", s=40, zorder=5)
    label_point(ax, (k_star, i_star),
                f"steady state: k* = {k_star:.4f}, s·f(k*) = (n + δ)·k* = {i_star:.4f}",
                (-20, -70), fontsize=10)

    # Dotted guides down to the axes so k* and i* can be read off directly.
    ax.plot([k_star, k_star], [0, i_star], color="#888888", linestyle=":", linewidth=1)
    ax.plot([0, k_star], [i_star, i_star], color="#888888", linestyle=":", linewidth=1)

    ax.set_xlim(0, 2.5 * k_star)
    ax.set_ylim(0, None)
    ax.set_xlabel("capital per worker (k)")
    ax.set_ylabel("investment / break-even investment")
    ax.set_title("Saving per worker meets break-even investment at k*")
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_golden_rule_gap(out_path):
    """Steady-state output f(k*) and steady-state break-even investment
    (n+delta)*k* against steady-state k*. In a steady state investment equals
    break-even, so c* = f(k*) - (n+delta)*k* is the vertical gap between the
    two curves. The gap is widest at k_gold, where f'(k) = n + delta -- the
    tangent to f is parallel to the break-even line. Solving
    alpha*A*k^(alpha-1) = n + delta gives exactly the closed-form k* at s = alpha."""
    k_gold = closed_form_k_star(ALPHA)
    k_grid = np.linspace(0, 2.2 * k_gold, 500)  # steady-state capital levels
    f_vals = f_per_worker(k_grid)               # steady-state output per worker
    be_vals = (N + DELTA) * k_grid              # steady-state break-even investment
    y_gold = f_per_worker(k_gold)
    c_gold = y_gold - (N + DELTA) * k_gold      # the widest gap

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.plot(k_grid, f_vals, color=BLUE, linewidth=2, label="steady-state output f(k*)")
    ax.plot(k_grid, be_vals, color=RED, linewidth=2,
            label="steady-state break-even investment (n + δ)·k*")

    # Shade the gap wherever it's positive: that vertical distance is c*.
    ax.fill_between(k_grid, be_vals, f_vals, where=f_vals >= be_vals, color=GREEN,
                    alpha=0.15, label="c* = f(k*) − (n + δ)·k*")

    # Tangent to f at k_gold: slope n + delta, parallel to the break-even line.
    tangent = y_gold + (N + DELTA) * (k_grid - k_gold)
    ax.plot(k_grid, tangent, color="#888888", linestyle="--", linewidth=1,
            label="tangent at k_gold (slope n + δ, parallel to break-even)")

    # The Golden Rule gap as a double-headed arrow.
    ax.annotate("", xy=(k_gold, y_gold), xytext=(k_gold, (N + DELTA) * k_gold),
                arrowprops=dict(arrowstyle="<->", color="black", lw=1.8))
    label_point(ax, (k_gold, (y_gold + (N + DELTA) * k_gold) / 2),
                f"max c* = {c_gold:.4f}\nat k_gold = {k_gold:.4f}", (15, 20), fontsize=10)

    # Today's 15% and the advisor's 50% steady states: smaller gaps on either side.
    for s_mark, name in [(S_BASE, "s = 15%"), (S_ADVISOR, "s = 50%")]:
        k_m = closed_form_k_star(s_mark)
        y_m, be_m = f_per_worker(k_m), (N + DELTA) * k_m
        ax.annotate("", xy=(k_m, y_m), xytext=(k_m, be_m),
                    arrowprops=dict(arrowstyle="<->", color=ORANGE, lw=1.4))
        label_point(ax, (k_m, (y_m + be_m) / 2), f"{name}: c* = {y_m - be_m:.4f}",
                    (12, -5), color=ORANGE)

    ax.set_xlim(0, 2.2 * k_gold)
    ax.set_ylim(0, None)
    ax.set_xlabel("steady-state capital per worker (k*)")
    ax.set_ylabel("steady-state output per worker (y*)")
    ax.set_title("c* is the gap between f(k*) and (n + δ)·k*: widest at the Golden Rule")
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)
    return k_gold, c_gold


def dc_star_ds(s, alpha=ALPHA):
    """Derivative of c*(s). Since ln c* = ln(1-s) + (alpha/(1-alpha))*ln s + const,
    dc*/ds = c*(s) * [alpha/((1-alpha)*s) - 1/(1-s)], which is zero only at
    s = alpha: positive below it (c* rising), negative above it (c* falling)."""
    return c_star_closed_form(s, alpha=alpha) * (alpha / ((1 - alpha) * s) - 1 / (1 - s))


def plot_golden_rule_proof(out_path):
    """dc*/ds on a fine grid: positive for s < alpha (c* rising), zero at
    alpha, negative after (c* falling) -- one sign change, so s = alpha is the
    unique maximum and every other s gives a lower c*. (c*(s) itself is
    already drawn by the consumption sweep plot.)"""
    s_fine = np.linspace(0.005, 0.995, 2000)  # fine grid, open interval (0, 1)
    c_fine = c_star_closed_form(s_fine)
    c_gold = c_star_closed_form(ALPHA)
    d_fine = dc_star_ds(s_fine)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(s_fine, d_fine, color=BLUE, linewidth=2, label="dc*/ds")
    ax.axhline(0, color="black", linewidth=1)
    ax.axvline(ALPHA, color="#888888", linestyle=":", linewidth=1)
    ax.fill_between(s_fine, d_fine, 0, where=s_fine < ALPHA, color=ORANGE, alpha=0.15,
                    label="dc*/ds > 0: c* rising (s < α)")
    ax.fill_between(s_fine, d_fine, 0, where=s_fine > ALPHA, color=GREEN, alpha=0.15,
                    label="dc*/ds < 0: c* falling (s > α)")
    ax.scatter([ALPHA], [0], color="black", s=40, zorder=5)
    label_point(ax, (ALPHA, 0), f"dc*/ds = 0 at s = α = {ALPHA:.4f}\nmax c* = {c_gold:.4f}",
                (20, 30), fontsize=10)
    ax.set_ylim(-6, 6)  # the derivative blows up at s -> 0 and s -> 1
    ax.set_xlabel("saving rate s")
    ax.set_ylabel("dc*/ds")
    ax.set_title("dc*/ds = c*·[α/((1−α)s) − 1/(1−s)]: one sign change, at s = α")
    ax.legend(loc="upper right", fontsize=9)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)

    # Numbers behind the picture, for main() to print.
    off_alpha = np.abs(s_fine - ALPHA) > 1e-9  # every grid point except alpha itself
    return {
        "c_gold": c_gold,
        "max_other": float(np.max(c_fine[off_alpha])),                 # best c* anywhere else
        "all_below": bool(np.all(c_fine[off_alpha] < c_gold)),
        "rising_below": bool(np.all(d_fine[s_fine < ALPHA] > 0)),     # c* increasing before alpha
        "falling_above": bool(np.all(d_fine[s_fine > ALPHA] < 0)),    # c* decreasing after alpha
    }


def staircase(k0, s, alpha=ALPHA, n_steps=None, k_target=None):
    """Iteration path for a phase diagram:
    (k_t, k_t) -> (k_t, k_{t+1}) -> (k_{t+1}, k_{t+1}) -> ...
    i.e. a vertical move to the recurrence, then horizontal to the 45-degree
    line. Runs n_steps years, or until k is within 0.1% of k_target (the rest
    is invisible at plot scale). Returns the x and y coordinates."""
    xs, ys = [k0], [k0]
    k = k0
    step = 0
    while (n_steps is not None and step < n_steps) or \
          (k_target is not None and abs(k - k_target) > 1e-3 * k_target):
        k_next = step_k(k, s, alpha=alpha)
        xs += [k, k_next]
        ys += [k_next, k_next]
        k = k_next
        step += 1
    return xs, ys


def plot_phase_diagram(s, k0, out_path):
    """k today vs. k tomorrow: the recurrence k_{t+1} = (s*f(k) +
    (1-delta)*k)/(1+n) in blue, the 45-degree line in black, and the
    iteration path from k0 as a red staircase. The steady state is where
    the recurrence crosses the 45-degree line (k_{t+1} = k_t)."""
    k_star = closed_form_k_star(s)
    k_grid = np.linspace(0, 1.4 * k_star, 400)
    xs, ys = staircase(k0, s, k_target=k_star)  # stop once k is essentially at k*

    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot(k_grid, k_grid, color="black", linewidth=1.5, label="45° line: k_{t+1} = k_t")
    ax.plot(k_grid, step_k(k_grid, s), color=BLUE, linewidth=2,
            label=f"k_{{t+1}} = (s·f(k) + (1−δ)·k)/(1+n), s = {s:.0%}")
    ax.plot(xs, ys, color=RED, linewidth=1, label=f"iteration path from k_0 = {k0:g}")
    ax.scatter([k_star], [k_star], color="black", s=40, zorder=5)
    label_point(ax, (k_star, k_star), f"k* = {k_star:.4f}", (0, -70), fontsize=10, ha="center")

    # Start both axes where the iteration path starts (k_0) and end them just
    # past k* (~5.4), cutting empty space so the path fills the plot.
    ax.set_xlim(k0, 1.1 * k_star)
    ax.set_ylim(k0, 1.1 * k_star)
    ax.set_xlabel("k today (k_t)")
    ax.set_ylabel("k tomorrow (k_{t+1})")
    ax.set_title("Phase diagram: stepping k forward to the steady state")
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_phase_diagram_no_steady_state(s, k0, alpha, T, finder_result, out_path):
    """The same k today vs. k tomorrow picture as Part 4, for a case with
    no steady state (Part 6, alpha = 1). With alpha = 1 the recurrence is a
    straight line through the origin, k_{t+1} = k*(1 + s*A - delta)/(1+n),
    so it never crosses the 45-degree line except at k = 0. The staircase
    is drawn for a fixed T years, since there is no k* to stop at."""
    # Iteration path for T years (no convergence test -- nothing to converge to).
    xs, ys = staircase(k0, s, alpha=alpha, n_steps=T)

    k_max = 1.1 * xs[-1]  # axes just past where the path ends
    k_grid = np.linspace(0, k_max, 400)
    slope = (1 + s * A - DELTA) / (1 + N)  # the recurrence's constant slope at alpha = 1

    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot(k_grid, k_grid, color="black", linewidth=1.5, label="45° line: k_{t+1} = k_t")
    ax.plot(k_grid, step_k(k_grid, s, alpha=alpha), color=BLUE, linewidth=2,
            label=f"k_{{t+1}} = (s·A·k + (1−δ)·k)/(1+n), slope {slope:.4f}")
    ax.plot(xs, ys, color=RED, linewidth=1,
            label=f"iteration path from k_0 = {k0:g}, {T} years")
    ax.scatter([0], [0], color="black", s=40, zorder=5)  # the only crossing
    label_point(ax, (0, 0), "only crossing: k = 0", (60, 12), fontsize=10)

    # Report what the steady-state finder said, so the picture and the code agree.
    ax.text(0.97, 0.05,
            f"No steady state: slope > 1, k grows forever\n"
            f"finder status: {finder_result['status']} after "
            f"{finder_result['iterations']} iterations, k* = {finder_result['k_star']}",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=9,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#888888"))

    ax.set_xlim(0, k_max)
    ax.set_ylim(0, k_max)
    ax.set_xlabel("k today (k_t)")
    ax.set_ylabel("k tomorrow (k_{t+1})")
    ax.set_title(f"Phase diagram at α = {alpha:g}, s = {s:.0%}: no steady state")
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def consumption_sweep(s_grid):
    """Steady-state c* for every s on the grid, found by iterating (the same
    finder as Part 2) rather than the closed form."""
    c_vals = []
    for s in s_grid:
        ss = find_steady_state(s)  # iterate to k* at this saving rate
        c_vals.append(steady_state_values(ss["k_star"], s)["c"])  # c* = (1-s)*f(k*)
    return np.array(c_vals)


def plot_solow_diagram_alpha_one(saving_rates, finder_results, out_path, k_max=20):
    """Part 4's Solow diagram redrawn at alpha = 1 (Part 6). With f(k) = A*k,
    saving per worker s*A*k is a straight line through the origin, just like
    break-even investment (n+delta)*k. Two lines through the origin only meet
    at k = 0, so there is no positive steady state: if s*A > n + delta saving
    always beats break-even and k grows forever; if s*A < n + delta it always
    falls short and k shrinks to zero."""
    k_grid = np.linspace(0, k_max, 300)
    colors = [BLUE, ORANGE]  # one color per saving rate

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.plot(k_grid, (N + DELTA) * k_grid, color=RED, linewidth=2,
            label=f"break-even investment (n + δ)·k, slope {N + DELTA:.3f}")

    for s, color in zip(saving_rates, colors):
        slope = s * A  # slope of saving per worker when alpha = 1
        verdict = "k grows forever" if slope > N + DELTA else "k shrinks to zero"
        ax.plot(k_grid, slope * k_grid, color=color, linewidth=2,
                label=f"saving per worker s·A·k, s = {s:.0%}, slope {slope:.3f} → {verdict}")

        # Arrow showing which way capital moves at this s, placed in open space:
        # between the saving line and break-even when saving is above it,
        # below the saving line when it is below.
        r = finder_results[s]
        grows = slope > N + DELTA
        y_arrow = (0.5 * (slope + N + DELTA) if grows else 0.3 * slope) * 0.7 * k_max
        x_from, x_to = (0.6, 0.8) if grows else (0.8, 0.6)  # right = k rises, left = k falls
        ax.annotate("", xy=(x_to * k_max, y_arrow), xytext=(x_from * k_max, y_arrow),
                    arrowprops=dict(arrowstyle="->", color=color, lw=2))
        ax.text(0.7 * k_max, y_arrow, f"finder: {r['status']}, k* = {r['k_star']}",
                color=color, fontsize=8, ha="center", va="bottom")

    # The only crossing, labeled from below the lines so the text crosses none of them.
    ax.scatter([0], [0], color="black", s=40, zorder=5)
    ax.annotate("only crossing: k = 0 (no positive k*)", xy=(0, 0),
                xytext=(0.25 * k_max, 0.013 * (S_PART6[0] * A) * k_max), fontsize=9,
                arrowprops=dict(arrowstyle="-", color="#888888", lw=0.8))

    ax.set_xlim(0, k_max)
    ax.set_ylim(0, None)
    ax.set_xlabel("capital per worker (k)")
    ax.set_ylabel("investment / break-even investment")
    ax.set_title("Solow diagram at α = 1: straight lines never cross, no steady state")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_consumption_sweep(s_grid, c_vals, out_path):
    """c* against s, with the grid maximum and the Golden Rule s = alpha
    both marked."""
    i_max = int(np.argmax(c_vals))  # grid point with the highest c*
    s_max, c_max = s_grid[i_max], c_vals[i_max]
    c_golden = c_star_closed_form(ALPHA)  # c* exactly at s = alpha

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(s_grid, c_vals, color=BLUE, linewidth=2, marker="o", markersize=3,
            label="steady-state consumption c*(s)")
    ax.axvline(ALPHA, color="black", linestyle="--", linewidth=1,
               label=f"Golden Rule: s = α = {ALPHA:.4f}")
    ax.scatter([s_max], [c_max], color=RED, s=50, zorder=5, label="grid maximum")
    label_point(ax, (s_max, c_max), f"grid max: s = {s_max:.2f}, c* = {c_max:.4f}", (40, -90))
    ax.scatter([ALPHA], [c_golden], color="black", s=30, zorder=6)
    label_point(ax, (ALPHA, c_golden), f"Golden Rule: c* = {c_golden:.4f}", (-150, 20))

    # Mark the country's current rate and the advisor's proposal on the curve.
    for s_mark, name in [(S_BASE, "today"), (S_ADVISOR, "advisor")]:
        c_mark = c_star_closed_form(s_mark)
        ax.scatter([s_mark], [c_mark], color=ORANGE, s=30, zorder=5)
        label_point(ax, (s_mark, c_mark), f"{name}: s = {s_mark:.0%}, c* = {c_mark:.4f}",
                    (15, -25) if name == "today" else (20, 15))

    ax.set_ylim(0, 1.9)  # headroom above the peak for the Golden Rule label
    ax.set_xlabel("saving rate s")
    ax.set_ylabel("steady-state consumption per worker c*")
    ax.set_title("Steady-state consumption vs. saving rate")
    ax.legend(loc="lower center", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)
    return s_max, c_max


# ---------------------------------------------------------------------------
# section 10. Part 5 -- the transition: a country that changes its mind
# ---------------------------------------------------------------------------

def transition_summary(run, c_old):
    """The three numbers Part 5 asks for: c in year 0, the first year c
    exceeds the old steady-state level, and c in the final year."""
    above = np.nonzero(run["c"] > c_old)[0]  # years where consumption beats the old level
    return {
        "c0": run["c"][0],
        "first_above": int(above[0]) if above.size else None,
        "c_end": run["c"][-1],
    }


def plot_transition(run, c_old, summary, s_new, out_path):
    """Consumption per worker over the transition (blue) against the old
    steady-state level (black), with year 0, the crossing year, and the
    final year labeled."""
    years = np.arange(len(run["c"]))
    T = years[-1]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(years, run["c"], color=BLUE, linewidth=2,
            label=f"consumption per worker, s = {s_new:.4g}")
    ax.axhline(c_old, color="black", linewidth=1.2,
               label=f"old level (s = {S_BASE:.0%}): c* = {c_old:.4f}")

    # Year 0: the immediate drop.
    ax.scatter([0], [summary["c0"]], color=RED, zorder=5)
    label_point(ax, (0, summary["c0"]), f"year 0: c = {summary['c0']:.4f}", (20, 15))

    # First year consumption beats the old level (if it ever does).
    if summary["first_above"] is not None:
        t_x = summary["first_above"]
        ax.scatter([t_x], [run["c"][t_x]], color=RED, zorder=5)
        label_point(ax, (t_x, run["c"][t_x]),
                    f"first above old level: year {t_x}, c = {run['c'][t_x]:.4f}", (15, -40))

    # Final year.
    ax.scatter([T], [summary["c_end"]], color=RED, zorder=5)
    label_point(ax, (T, summary["c_end"]), f"year {T}: c = {summary['c_end']:.4f}",
                (-150, -30), ha="left")

    ax.set_xlabel("years since the switch")
    ax.set_ylabel("consumption per worker c")
    ax.set_title(f"Transition from the 15% steady state to s = {s_new:.4g}")
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def growth_rates(y):
    """Year-on-year growth of y: g_t = y_t / y_{t-1} - 1, for t = 1..T.
    Index t-1 of the returned array holds year t."""
    return y[1:] / y[:-1] - 1


def plot_growth_paths(paths, out_path):
    """Growth, or level? Two panels: growth of y along each transition
    (A constant -- growth dies out) and along each technology run
    (A grows 2% a year -- growth settles at a positive rate)."""
    # Shared x and y axes so the two panels can be compared side by side.
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), sharex=True, sharey=True)
    ax2.tick_params(labelleft=True)  # keep the right panel's y tick labels visible
    ax1.set_xlim(0, 100)  # zoom in on the first 100 years (shared, so applies to both panels)

    # Left: A constant, growth rate of y along each path.
    for label, y, color in paths["no_tech"]:
        ax1.plot(np.arange(1, len(y)), 100 * growth_rates(y), color=color, linewidth=2, label=label)
    ax1.axhline(0, color="black", linewidth=1)
    ax1.set_xlabel("year")
    ax1.set_ylabel("growth rate of y (%)")
    ax1.set_title("A constant: growth fades to zero")
    ax1.legend(fontsize=9)

    # Right: A growing 2% a year, growth rate of y for each saving rate.
    for label, y, color in paths["tech"]:
        ax2.plot(np.arange(1, len(y)), 100 * growth_rates(y), color=color, linewidth=2, label=label)
    ax2.axhline(100 * G_BALANCED, color="black", linestyle="--", linewidth=1,
                label=f"(1.02)^(1/(1−α)) − 1 = {100 * G_BALANCED:.3f}%")
    ax2.set_xlabel("year")
    ax2.set_ylabel("growth rate of y (%)")
    ax2.set_title("A grows 2%/yr: same long-run growth, different levels")
    ax2.legend(fontsize=9)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_tech_levels(tech_runs, out_path):
    """Income per worker over 300 years with technology growth, on a log
    scale: parallel lines mean the same growth rate at different levels."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for (label, run, color), (offset, ha) in zip(tech_runs, [((-10, -55), "right"), ((-150, 0), "left")]):
        years = np.arange(len(run["y"]))
        ax.plot(years, run["y"], color=color, linewidth=2, label=label)
        ax.scatter([years[-1]], [run["y"][-1]], color=color, zorder=5)
        label_point(ax, (years[-1], run["y"][-1]), f"y_300 = {run['y'][-1]:.2f}", offset, ha=ha)
    ax.set_yscale("log")
    ax.set_xlabel("year")
    ax.set_ylabel("income per worker y (log scale)")
    ax.set_title("Technology grows 2%/yr: saving shifts the level, not the slope")
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 11. main
# ---------------------------------------------------------------------------

def main():
    # Part 1's run doubles as Planning's stocks-vs-flows example.
    run1 = simulate(K0, L0, S_BASE, T_PART1)

    # --- Planning ---
    print("=== Planning ===")

    # Stocks vs. flows: count what comes back from a T-year run.
    print(f"Over T = {T_PART1} years: {len(run1['K'])} values of K (T+1 moments), "
          f"{len(run1['S'])} values of saving (T years between moments)")

    # Part 5 needs to start AT the 15% steady state.
    k_star_base = closed_form_k_star(S_BASE)
    print(f"Starting capital for Part 5: k* (s = 15%) = (0.15/0.052)^1.5 = {k_star_base:.4f}, "
          f"so K_0 = k*·L_0 = {k_star_base * L0:.2f}")

    # Run the journey's pseudocode loop: sit at the 15% steady state for
    # T_SWITCH years, then switch to 50%. If k_start is truly a steady state,
    # k must not move at all before the switch.
    plan_run = planning_loop(k_star_base, T_PART5, T_SWITCH)
    drift = float(np.max(np.abs(plan_run["k"][:T_SWITCH + 1] - k_star_base)))
    print(f"Planning loop: max drift of k before t_switch = {T_SWITCH} is {drift:.2e} "
          f"({pass_fail(drift < 1e-6)}); k[T] = {plan_run['k'][-1]:.4f}")

    # --- Part 1: build the economy and step it forward ---
    print("\n=== Part 1: 100 years at s = 15% ===")
    print_table(
        [{"t": t, "K": run1["K"][t], "L": run1["L"][t], "Y": run1["Y"][t],
          "k": run1["k"][t], "y": run1["y"][t], "c": run1["c"][t]}
         for t in REPORT_YEARS_PART1],
        [("t", "year", "{:d}", 5), ("K", "K", "{:.4f}", 10), ("L", "L", "{:.4f}", 10),
         ("Y", "Y", "{:.4f}", 10), ("k", "k", "{:.4f}", 8), ("y", "y", "{:.4f}", 8),
         ("c", "c", "{:.4f}", 8)],
    )

    # Accounting identity over the whole run (and at every year along the way).
    total_change = run1["K"][-1] - run1["K"][0]
    net = run1["S"].sum() - run1["D"].sum()
    gap = accounting_identity_gap(run1)
    print(f"Accounting identity: K_T - K_0 = {total_change:.10f}, "
          f"sum(S) - sum(D) = {net:.10f}")
    print(f"  max gap over every year = {gap:.2e} ({pass_fail(gap < 1e-6)})")

    # --- Part 2: where does it settle? ---
    print("\n=== Part 2: the steady state at s = 15% ===")
    ss = find_steady_state(S_BASE, k0=1.0)
    print(f"Iterative finder: status = {ss['status']}, iterations = {ss['iterations']}")
    vals = steady_state_values(ss["k_star"], S_BASE)
    long_run = simulate(K0, L0, S_BASE, T_LONG)  # long enough to reach the 1% band
    t_1pct = years_to_within(long_run["k"], ss["k_star"])
    ss_gap = abs(vals["i"] - vals["breakeven"])
    print_table(
        [{**vals, "t1": t_1pct, "gap": ss_gap}],
        [("k", "k*", "{:.6f}", 10), ("y", "y*", "{:.6f}", 10), ("c", "c*", "{:.6f}", 10),
         ("i", "s·y*", "{:.6f}", 10), ("breakeven", "(n+δ)·k*", "{:.6f}", 10),
         ("gap", "|s·y* − (n+δ)k*|", "{:.2e}", 17), ("t1", "years to 1% of k*", "{:d}", 17)],
    )
    print(f"Steady-state condition s·y* = (n+δ)·k*: {pass_fail(ss_gap < 1e-6)}")

    # Three ways to k*: closed form, stepping forward, Newton-Raphson.
    nr = newton_steady_state(S_BASE)
    print("\nThree ways to k* (s = 15%):")
    print_table(
        [
            {"method": "closed form", "status": "exact", "k": k_star_base, "iters": 0,
             "gap": 0.0},
            {"method": "stepping forward", "status": ss["status"], "k": ss["k_star"],
             "iters": ss["iterations"], "gap": abs(ss["k_star"] - k_star_base)},
            {"method": "Newton-Raphson", "status": nr["status"], "k": nr["root"],
             "iters": nr["iterations"], "gap": abs(nr["root"] - k_star_base)},
        ],
        [("method", "method", "{}", 16), ("status", "status", "{}", 10),
         ("k", "k*", "{:.10f}", 14), ("iters", "iterations", "{:d}", 10),
         ("gap", "|k* − closed form|", "{:.2e}", 18)],
    )
    max_gap = max(abs(ss["k_star"] - k_star_base), abs(nr["root"] - k_star_base))
    print(f"All three agree to within 1e-6: {pass_fail(max_gap < 1e-6)}")

    # Newton-Raphson, iteration by iteration.
    print("\nNewton-Raphson iterations (s = 15%):")
    print_table(
        [{"i": i, "k": k, "g": steady_state_residual(k, S_BASE), "err": abs(k - k_star_base)}
         for i, k in enumerate(nr["history"])],
        [("i", "iteration", "{:d}", 9), ("k", "k_i", "{:.10f}", 15),
         ("g", "g(k_i)", "{:.3e}", 11), ("err", "|k_i − k*|", "{:.3e}", 11)],
    )

    # --- Part 3: a dictionary of saving rates ---
    print("\n=== Part 3: a dictionary of saving rates ===")
    scenarios = run_scenarios(SAVING_RATES)

    print("Predicted (journey, by hand):")
    print_table(
        [{"name": name, **PREDICTIONS[name]} for name in SAVING_RATES],
        [("name", "scenario", "{}", 9), ("k", "k*", "{:.4f}", 8), ("y", "y*", "{:.4f}", 7),
         ("i", "i* = s·y*", "{:.4f}", 9), ("c", "c*", "{:.4f}", 7)],
    )

    print("Computed:")
    rows = []
    for name, sc in scenarios.items():
        v = sc["values"]
        rows.append({
            "name": name, "k": v["k"], "y": v["y"], "c": v["c"], "i": v["i"],
            "iters": sc["steady_state"]["iterations"], "t1": sc["years_to_1pct"],
            "cf": abs(v["k"] - sc["closed_form_k"]),
        })
    print_table(rows, [
        ("name", "scenario", "{}", 9), ("k", "k*", "{:.4f}", 8), ("y", "y*", "{:.4f}", 7),
        ("c", "c*", "{:.4f}", 7), ("i", "i* = s·y*", "{:.4f}", 9),
        ("iters", "iters to tol", "{:d}", 12), ("t1", "years to 1%", "{:d}", 11),
        ("cf", "|k* − closed|", "{:.1e}", 13),
    ])
    best = max(scenarios, key=lambda nm: scenarios[nm]["values"]["c"])  # highest c* in the table
    print("y* vs. c*: y* rises with every increase in s, but c* rises only up to "
          f"s = 1/3 ({best} has the highest c*) and falls after it -- more saving "
          "always means more income, not always more consumption.")

    # --- Part 4: pictures ---
    print("\n=== Part 4: pictures ===")
    plot_solow_diagram(S_BASE, "part4_solow_diagram.png")
    print("Saved part4_solow_diagram.png")
    plot_solow_diagram_rates({"s = 15%": S_BASE, "s = 1/3": S_GOLDEN, "s = 50%": S_ADVISOR},
                             "part4_solow_diagram_rates.png")
    print("Saved part4_solow_diagram_rates.png")
    plot_phase_diagram(S_BASE, 1.0, "part4_phase_diagram.png")
    print("Saved part4_phase_diagram.png")

    c_sweep = consumption_sweep(S_SWEEP)
    s_max, c_max = plot_consumption_sweep(S_SWEEP, c_sweep, "part4_consumption_vs_saving.png")
    print("Saved part4_consumption_vs_saving.png")
    half_step = 0.01  # half the grid spacing: the best a 0.02 grid can resolve
    print(f"Grid maximum of c*: s = {s_max:.2f}, c* = {c_max:.6f}")
    print(f"Golden Rule s = α = {ALPHA:.6f}; |s_max − α| = {abs(s_max - ALPHA):.4f} "
          f"(≤ half the grid step {half_step}: {pass_fail(abs(s_max - ALPHA) <= half_step)})")

    # c* as the gap between f(k*) and (n+delta)*k*, widest at k_gold.
    k_gold, c_gold_gap = plot_golden_rule_gap("part4_golden_rule_gap.png")
    print("Saved part4_golden_rule_gap.png")
    print(f"Golden Rule capital (f'(k) = n + δ): k_gold = {k_gold:.4f}, max gap c* = {c_gold_gap:.4f}")

    # The proof plot: dc*/ds flips sign only at alpha, and no other s beats c*(alpha).
    proof = plot_golden_rule_proof("part4_golden_rule_proof.png")
    print("Saved part4_golden_rule_proof.png")
    print(f"c*(α) = {proof['c_gold']:.6f}; best c* at any other s on a 2000-point grid = "
          f"{proof['max_other']:.6f}, below c*(α) by {proof['c_gold'] - proof['max_other']:.2e} "
          f"({pass_fail(proof['all_below'])})")
    print(f"dc*/ds > 0 for every s < α: {pass_fail(proof['rising_below'])}; "
          f"dc*/ds < 0 for every s > α: {pass_fail(proof['falling_above'])}")

    # --- Part 5: the transition ---
    print("\n=== Part 5: a country that changes its mind ===")
    k_old = ss["k_star"]  # the 15% steady state from Part 2
    c_old = vals["c"]
    print(f"15% steady state: k* = {k_old:.4f}, c* = {c_old:.4f}; "
          f"start the new runs at K_0 = k*·L_0 = {k_old * L0:.2f}")

    runs5 = {}
    summaries = {}
    for label, s_new, fname in [("s = 1/3", S_GOLDEN, "part5_transition_one_third.png"),
                                ("s = 50%", S_ADVISOR, "part5_transition_fifty.png")]:
        run = simulate(k_old * L0, L0, s_new, T_PART5)
        summary = transition_summary(run, c_old)
        runs5[label], summaries[label] = run, summary
        plot_transition(run, c_old, summary, s_new, fname)
        print(f"Saved {fname}")

    print_table(
        [{"name": label, "c0": sm["c0"],
          "first": "never" if sm["first_above"] is None else str(sm["first_above"]),
          "cT": sm["c_end"]} for label, sm in summaries.items()],
        [("name", "switch to", "{}", 9), ("c0", "c in year 0", "{:.4f}", 11),
         ("first", "first year c > old", "{}", 18), ("cT", f"c in year {T_PART5}", "{:.4f}", 13)],
    )

    adv_wins = np.nonzero(runs5["s = 50%"]["c"] > runs5["s = 1/3"]["c"])[0]  # years 50% out-consumes 1/3
    if adv_wins.size:
        print(f"Years the 50% country consumes more than the 1/3 country: {adv_wins.tolist()}")
    else:
        print("The 50% country never consumes more than the 1/3 country in any of the "
              f"{T_PART5 + 1} years.")

    # Growth, or level? Growth of y along each path (A constant).
    print("\nGrowth rate of y along each path (A constant):")
    g_paths = {"Part 1: s = 15% from k = 1": run1["y"],
               "Part 5: switch to 1/3": runs5["s = 1/3"]["y"],
               "Part 5: switch to 50%": runs5["s = 50%"]["y"]}
    print_table(
        [{"name": name, **{f"g{t}": 100 * growth_rates(y)[t - 1] for t in GROWTH_REPORT_YEARS}}
         for name, y in g_paths.items()],
        [("name", "path", "{}", 26)]
        + [(f"g{t}", f"year {t} (%)", "{:.5f}", 12) for t in GROWTH_REPORT_YEARS],
    )

    # Let technology grow 2% a year for 300 years, from K_0 = L_0 = 100.
    print(f"\nTechnology growing {A_GROWTH:.0%} a year, {T_TECH} years:")
    tech_runs = []
    tech_rows = []
    for label, s, color in [("s = 15%", S_BASE, BLUE), ("s = 50%", S_ADVISOR, ORANGE)]:
        run = simulate(K0, L0, s, T_TECH, g_a=A_GROWTH)
        tech_runs.append((label, run, color))
        tech_rows.append({"name": label, "g": 100 * growth_rates(run["y"])[-1],
                          "y": run["y"][-1]})
    print_table(tech_rows, [("name", "saving rate", "{}", 11),
                            ("g", f"growth of y, year {T_TECH} (%)", "{:.5f}", 26),
                            ("y", f"y in year {T_TECH}", "{:.4f}", 13)])
    print(f"Balanced-growth rate from theory: (1.02)^(1/(1−α)) − 1 = {100 * G_BALANCED:.5f}% -- "
          f"the same for both; saving only sets the level "
          f"(ratio y_50%/y_15% = {tech_rows[1]['y'] / tech_rows[0]['y']:.4f}).")

    plot_growth_paths(
        {"no_tech": [(label, y, color) for (label, y), color
                     in zip(g_paths.items(), [BLUE, GREEN, ORANGE])],
         "tech": [(label, run["y"], color) for label, run, color in tech_runs]},
        "part5_growth_rates.png",
    )
    print("Saved part5_growth_rates.png")
    plot_tech_levels(tech_runs, "part5_technology_levels.png")
    print("Saved part5_technology_levels.png")

    # --- Part 6: break it -- alpha = 1 ---
    print("\n=== Part 6: α = 1 (no diminishing returns, no steady state) ===")
    alpha1_results = {s: find_steady_state(s, alpha=ALPHA_ONE) for s in S_PART6}
    print_table(
        [{"s": s, "status": r["status"],
          "k": "None" if r["k_star"] is None else f"{r['k_star']:.4f}",
          "iters": r["iterations"],
          "ok": pass_fail(r["status"] != "converged" and r["k_star"] is None)}
         for s, r in alpha1_results.items()],
        [("s", "s", "{:.2f}", 5), ("status", "status", "{}", 12), ("k", "k*", "{}", 6),
         ("iters", "iterations", "{:d}", 10), ("ok", "reports failure", "{}", 15)],
    )
    slope = (1 + S_BASE * A - DELTA) / (1 + N)  # k_{t+1} = slope * k_t when alpha = 1
    print(f"At α = 1, s = {S_BASE:.0%}: k_(t+1) = {slope:.4f}·k_t -- slope > 1, "
          "so k grows forever and never meets the 45° line (except at k = 0)")
    plot_phase_diagram_no_steady_state(S_BASE, 1.0, ALPHA_ONE, T_PHASE_ALPHA_ONE,
                                       alpha1_results[S_BASE], "part6_phase_diagram_alpha_one.png")
    print("Saved part6_phase_diagram_alpha_one.png")

    # The typical steady-state (Solow) diagram at alpha = 1, for both Part 6 saving rates.
    plot_solow_diagram_alpha_one(S_PART6, alpha1_results, "part6_solow_diagram_alpha_one.png")
    print("Saved part6_solow_diagram_alpha_one.png")


if __name__ == "__main__":
    main()

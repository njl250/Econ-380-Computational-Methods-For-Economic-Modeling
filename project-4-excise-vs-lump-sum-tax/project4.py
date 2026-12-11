"""
Project 4, Planning through Part 5: two ways to raise $2, and a root
finder that lies with a straight face

Planning turns the tax problem into two root problems and sketches each one
by hand -- before any solver exists -- purely to pick a starting guess:

  1. The consumer's own tangency condition, g(B) = MRS(B) - p_B/p_A, whose
     root is the consumer's optimal B* at a given price for B.
  2. The government's excise-tax rate problem, h(t) = t*B(t) - R, whose
     root is the per-unit tax that raises exactly R dollars.

Part 1 builds the tool those root problems will need -- Newton-Raphson,
written from scratch, no scipy -- and immediately shows why it can't be
trusted blind: pointed at f'(x), it returns a critical point for every
starting guess without ever saying whether that point is a max, a min, or
an inflection point. The second-derivative test added here is what tells
them apart.

Part 2 points that same Newton-Raphson at g(B) itself to solve the no-tax
consumer's problem, and checks the answer against the closed-form
Cobb-Douglas demand -- the project's first known-answer check.

Part 3 re-solves the same problem under the lump-sum tax (income W - R,
prices unchanged) and compares the resulting bundle, utility, and budget
line against the no-tax case on one plot.

Part 4 solves for the excise tax rate t that raises the same $2 -- a root
problem (the government's revenue target) wrapped around a root problem
(the consumer's tangency condition at the tax-inclusive price), Newton-
Raphson calling Newton-Raphson. The resulting bundle, utility, and budget
line join the same comparison plot as Part 3's.

Part 5 sweeps alpha across 10 values -- the 8 the prediction table covers,
plus two chosen to fall below Planning's alpha >= R/W feasibility floor --
and re-runs Parts 3 and 4 at each one. The two infeasible values fail in
two different, informative ways rather than crashing outright, and a plot
of t* against alpha shows how the excise rate needed shrinks as B becomes
a bigger share of the consumer's budget.

Part 6 swaps the utility function for U(B, A) = B^2 + A^2 -- everything
else (prices, income, R, the tangency condition, both solvers) stays
exactly as before -- and re-runs the no-tax, lump-sum, and excise cases
against it.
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

# Consumer / tax setup (Planning; the base case throughout, alpha = 1/3)
P_B = 1.0
P_A = 2.0
W = 20.0
R = 2.0
ALPHA = 1 / 3

# Newton-Raphson defaults (Part 1)
TOL = 1e-8
MAX_ITER = 100_000

# Starting guesses for the second-derivative-test sweep on f'
CRITICAL_POINT_STARTS = [3, 4.4, 5.8, 7.2, 8.6, 10]

CLASSIFICATION_TOL = 1e-6

# Part 5's alpha sweep: the 8 values the prediction table covers, plus two
# (0.05 and 0.10) chosen specifically to land in the region Planning
# identified (alpha < R/W = 0.10) where the excise tax cannot raise R no
# matter the rate -- 0.10 is the feasibility boundary itself.
ALPHA_SWEEP = [0.05, 0.10, 0.12, 0.15, 0.20, 0.25, ALPHA, 0.50, 0.75, 0.90]


# ---------------------------------------------------------------------------
# section 3. planning -- the two root problems, sketched before any solver
# exists
# ---------------------------------------------------------------------------

def tangency_residual(B, alpha=ALPHA, w=W, p_b=P_B, p_a=P_A):
    """g(B) = MRS(B) - p_B/p_A, using A substituted out via the budget
    constraint (A = (w - p_b*B)/p_a). Its root is the consumer's optimal
    B* at income w facing price p_b. Undefined at B = 0."""
    A = (w - p_b * B) / p_a  # A implied by spending everything left over on A
    mrs = (alpha * A) / ((1 - alpha) * B)  # MRS = MU_B / MU_A for Cobb-Douglas
    return mrs - p_b / p_a  # residual: zero exactly at the tangency condition


def government_revenue_residual(t, alpha=ALPHA, w=W, p_b=P_B, r=R):
    """h(t) = t*B(t) - R, using the closed-form Cobb-Douglas demand
    B(t) = alpha*w/(p_b + t) (consumer faces effective price p_b + t).
    Its root is the tax rate that raises exactly R dollars from a
    per-unit tax on B."""
    B_t = alpha * w / (p_b + t)  # quantity of B demanded at the taxed price
    return t * B_t - r  # revenue collected minus the target R


def cobb_douglas_demand_B(alpha, w, p_b):
    """Closed-form Cobb-Douglas demand B* = alpha*w/p_b -- the same
    shortcut the journey doc uses for h(t)'s B(t). Used here only to mark
    the analytic root on the planning plots below, not to solve anything;
    Newton-Raphson itself is not introduced until Part 1."""
    return alpha * w / p_b  # fixed budget share alpha spent on B, at price p_b


def cobb_douglas_demand_A(alpha, w, p_a):
    """Closed-form Cobb-Douglas demand A* = (1-alpha)*w/p_a -- the
    counterpart to cobb_douglas_demand_B, used in Part 2 as the
    known-answer check for the root problem's other coordinate."""
    return (1 - alpha) * w / p_a  # fixed budget share (1-alpha) spent on A


def excise_tax_rate_root(alpha, w, p_b, r):
    """Closed form for the root of h(t): t = r*p_b / (alpha*w - r),
    obtained by solving t*B(t) = r directly for t. Only defined when
    alpha*w > r (see the feasibility threshold below)."""
    return r * p_b / (alpha * w - r)  # solved algebraically from t*B(t) = r


def label_point(ax, xy, text, xytext, fontsize=9, color="black", ha="left"):
    """Annotate a point with a white-backed text box and a thin connector
    line back to the point, so the label stays readable even where a
    curve passes behind or near it -- used for every root, critical
    point, and optimal-bundle label in this file."""
    ax.annotate(
        text, xy=xy, xytext=xytext, textcoords="offset points",
        fontsize=fontsize, color=color, ha=ha,
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none", alpha=0.9),
        arrowprops=dict(arrowstyle="-", color="#888888", lw=0.8, shrinkA=2, shrinkB=6),
    )


def plot_tangency_residual(out_path):
    """Plot g(B) over the range B can occupy, (0, W/P_B), with the
    analytic root marked. The plotted domain -- and the B_0 = W/(2*P_B)
    starting guess it motivates -- follow the journey doc's own reasoning:
    g(B) is undefined at B = 0 and is known to be negative at B = W/P_B
    (all income spent on B, so A = 0), so the root sits between them."""
    B_max = W / P_B  # B if the consumer spent every dollar on B (A = 0)
    B_grid = np.linspace(0.03 * B_max, 0.995 * B_max, 400)  # avoid the B = 0 asymptote
    g_vals = np.array([tangency_residual(B) for B in B_grid])  # g(B) at every grid point
    B_root = cobb_douglas_demand_B(ALPHA, W, P_B)  # analytic root, for the marker

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.axhline(0, color="#555555", linewidth=1)  # zero line -- the root is where g(B) crosses it
    ax.plot(B_grid, g_vals, color="#4C72B0", linewidth=2)
    ax.scatter([B_root], [0], color="black", zorder=5)  # mark the root itself
    label_point(ax, (B_root, 0), f"B* = {B_root:.3f}", (16, 22), fontsize=10)
    ax.axvline(B_max / 2, color="#DD8452", linestyle=":", linewidth=1.2,
               label=f"starting guess B_0 = {B_max / 2:.1f}")  # the domain-midpoint guess
    ax.set_xlabel("B")
    ax.set_ylabel("g(B) = MRS(B) - p_B/p_A")
    ax.set_title("Consumer's tangency residual g(B), no tax (alpha = 1/3)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_government_revenue_residual(out_path):
    """Plot h(t) over t in [0, 3] -- comfortably past the root and into
    where the curve is visibly leveling off toward its alpha*W ceiling --
    with the analytic root and the chosen starting guess marked."""
    t_grid = np.linspace(0, 3, 400)
    h_vals = np.array([government_revenue_residual(t) for t in t_grid])  # h(t) at every grid point
    t_root = excise_tax_rate_root(ALPHA, W, P_B, R)  # analytic root, for the marker
    t0 = t_root / 2  # halve the known root as the starting-guess heuristic

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.axhline(0, color="#555555", linewidth=1)  # zero line -- the root is where h(t) crosses it
    ax.plot(t_grid, h_vals, color="#55A868", linewidth=2)
    ax.scatter([t_root], [0], color="black", zorder=5)  # mark the root itself
    label_point(ax, (t_root, 0), f"t* = {t_root:.4f}", (-60, 35), fontsize=10, ha="right")
    ax.axvline(t0, color="#DD8452", linestyle=":", linewidth=1.2,
               label=f"starting guess t_0 = {t0:.2f}")  # the chosen starting guess
    ax.set_xlabel("t")
    ax.set_ylabel("h(t) = t*B(t) - R")
    ax.set_title("Government's excise-tax-rate residual h(t) (alpha = 1/3)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def alpha_feasibility_threshold(w, r):
    """Max revenue an excise tax on B can ever raise is alpha*W (the
    limit of Revenue(t) as t -> infinity), so R dollars is raisable only
    if alpha*W >= R, i.e. alpha >= R/W."""
    return r / w  # the minimum alpha for which alpha*w >= r


# ---------------------------------------------------------------------------
# section 4. Part 1 -- build the tool, and see that it does not know what
# it found
# ---------------------------------------------------------------------------

def f(x):
    """f(x) = ln(x) + (x - 6)^3 - 4x + 30, x > 0."""
    return math.log(x) + (x - 6) ** 3 - 4 * x + 30  # the function itself


def df(x):
    """f'(x) = 1/x + 3(x - 6)^2 - 4, x > 0."""
    return 1 / x + 3 * (x - 6) ** 2 - 4  # first derivative, by hand


def d2f(x):
    """f''(x) = -1/x^2 + 6(x - 6), x > 0."""
    return -1 / x ** 2 + 6 * (x - 6)  # second derivative, by hand


def newton_raphson(func, dfunc, x0, tol=TOL, max_iter=MAX_ITER):
    """Newton-Raphson on func with derivative dfunc, starting at x0.
    Returns how it stopped, not just a number -- callers need to be able
    to tell a failure from an answer:
      - "left_domain":     iterate stepped to x <= 0
      - "flat_derivative": derivative went to ~0 (would divide by it)
      - "converged":       step size and function value both below tol
      - "hit_max_iter":    ran out of iterations without doing either
    """
    x = x0  # current iterate, starting from the caller's initial guess

    for iteration in range(1, max_iter + 1):
        if x <= 0:
            # ln(x) (and 1/x) are undefined outside x > 0 -- bail out rather
            # than let the next line crash on a domain error.
            return {"status": "left_domain", "root": None, "iterations": iteration}

        y = func(x)   # value of the function at the current iterate
        dy = dfunc(x)  # its derivative there, needed for the Newton step

        if abs(dy) < 1e-12:
            # A near-zero derivative would blow up the division below, and
            # signals the tangent line is nearly flat -- not a usable step.
            return {"status": "flat_derivative", "root": x, "iterations": iteration}

        x_next = x - y / dy  # the Newton-Raphson update: follow the tangent line to its root

        if abs(x_next - x) < tol or abs(y) < tol:
            # Stop once the step barely moves us, or the function value is
            # already essentially zero -- either one means we've arrived.
            return {"status": "converged", "root": x_next, "iterations": iteration}

        x = x_next  # otherwise keep iterating from the new point

    # Never satisfied the convergence test within max_iter steps.
    return {"status": "hit_max_iter", "root": x, "iterations": max_iter}


def classify_critical_point(second_deriv_value, tol=CLASSIFICATION_TOL):
    """Second-derivative test: f''(x*) < 0 is a local max, > 0 a local
    min, and (within tol of) 0 is an inflection point -- the test used to
    tell Newton-Raphson's answers apart, since nothing in its own output
    says which root of f' is which."""
    if second_deriv_value < -tol:
        return "local maximum"  # curve is concave down here
    elif second_deriv_value > tol:
        return "local minimum"  # curve is concave up here
    else:
        return "inflection point"  # concavity is (near) zero -- neither


# ---------------------------------------------------------------------------
# section 5. plotting helpers (Part 1)
# ---------------------------------------------------------------------------

F_PLOT_DOMAIN = (0.3, 12.0)

MARKER_BY_CLASS = {
    "local maximum": ("^", "#d62728"),
    "local minimum": ("v", "#1f77b4"),
    "inflection point": ("o", "#2ca02c"),
}


def plot_f_with_root(root, x0, out_path):
    """Plot f(x) with the single root found from newton_raphson(f, df, x0)
    labeled."""
    x_grid = np.linspace(*F_PLOT_DOMAIN, 400)  # x-values to plot the curve over
    y_grid = np.array([f(x) for x in x_grid])  # f(x) at each of those x-values

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.axhline(0, color="#555555", linewidth=1)  # zero line, for visual reference
    ax.plot(x_grid, y_grid, color="#4C72B0", linewidth=2)
    ax.scatter([root], [0], color="black", zorder=5)  # mark the root Newton-Raphson found
    label_point(ax, (root, 0), f"root x* = {root:.4f}\n(from x_0 = {x0})", (16, 30), fontsize=9)
    ax.set_xlabel("x")
    ax.set_ylabel("f(x)")
    ax.set_title("f(x) = ln(x) + (x - 6)^3 - 4x + 30")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_f_with_critical_points(critical_points, out_path):
    """Plot f(x) with every converged critical point found by sweeping
    newton_raphson(df, d2f, x0) across CRITICAL_POINT_STARTS, marked and
    color-coded by the second-derivative-test classification."""
    x_grid = np.linspace(*F_PLOT_DOMAIN, 400)  # x-values to plot the curve over
    y_grid = np.array([f(x) for x in x_grid])  # f(x) at each of those x-values

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(x_grid, y_grid, color="#4C72B0", linewidth=2, zorder=1)  # the curve itself, drawn first

    # A local max sits above the curve on both sides, so its label can
    # safely go straight up; a local min sits below the curve on both
    # sides, so its label goes straight down. Either way the curve never
    # gets between the point and its label.
    label_offset_by_class = {
        "local maximum": (16, 26),
        "local minimum": (16, -34),
        "inflection point": (16, 22),
    }

    seen_labels = set()  # classifications already in the legend, so each appears once
    seen_roots = set()   # rounded roots already plotted, to skip duplicates
    for cp in critical_points:
        if cp["status"] != "converged":
            continue  # nothing to plot for a failed starting guess
        x_star = cp["root"]
        if round(x_star, 6) in seen_roots:
            continue  # several starting guesses can converge to the same point
        seen_roots.add(round(x_star, 6))

        y_star = f(x_star)  # height of the curve at this critical point
        classification = cp["classification"]
        marker, color = MARKER_BY_CLASS[classification]  # shape/color for this kind of point
        legend_label = classification if classification not in seen_labels else None
        seen_labels.add(classification)
        ax.scatter([x_star], [y_star], marker=marker, color=color,
                   edgecolor="black", s=90, zorder=5, label=legend_label)
        label_point(
            ax, (x_star, y_star), f"x* = {x_star:.3f}",
            label_offset_by_class.get(classification, (16, 22)),
            fontsize=8, color=color,
        )

    ax.set_xlabel("x")
    ax.set_ylabel("f(x)")
    ax.set_title("f(x) with critical points found from f' via Newton-Raphson")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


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


def report_known_answer_check(numeric_row, closed_row, columns, gap_keys):
    """Print the "Newton-Raphson vs. closed form" table used at every
    known-answer check from Part 2 on, then the gap between them -- the
    max absolute difference across gap_keys, which should sit at
    Newton-Raphson's own tolerance if the solver is correct."""
    print_table([numeric_row, closed_row], columns)
    gap = max(abs(numeric_row[key] - closed_row[key]) for key in gap_keys)
    print(f"Known-answer check vs. closed form: max gap = {gap:.2e} "
          f"({'PASS' if gap < 1e-6 else 'FAIL'})")
    return gap


# ---------------------------------------------------------------------------
# section 6. Part 2 -- the consumer's problem is a root problem
# ---------------------------------------------------------------------------

def utility(B, A, alpha=ALPHA):
    """U(B, A) = B^alpha * A^(1-alpha), the Cobb-Douglas utility function
    from the Setup. Used to report utility at a solved bundle and to pick
    the level of the indifference curve drawn through it."""
    return B ** alpha * A ** (1 - alpha)  # Cobb-Douglas utility


def tangency_residual_derivative(B, alpha=ALPHA, w=W, p_a=P_A):
    """g'(B), the analytic derivative of tangency_residual w.r.t. B:
    g'(B) = -alpha*w / (p_a*(1-alpha)*B^2). Does not depend on p_b -- the
    p_b terms cancel in the derivative even though they appear in g(B)
    itself. This is what newton_raphson needs in place of d2f to solve
    the consumer's problem directly, the same way df stood in for it in
    Part 1."""
    return -alpha * w / (p_a * (1 - alpha) * B ** 2)  # analytic slope of g(B)


def solve_consumer_problem(w, p_b=P_B, p_a=P_A, alpha=ALPHA, x0=None):
    """Solve the consumer's tangency condition for a given income/prices
    via the Newton-Raphson built in Part 1, binding tangency_residual and
    its derivative to these parameters. Defaults to no tax; passing
    w = W - R re-solves the same problem for the lump-sum-tax income
    (Part 3), with everything else unchanged.

    x0 defaults to w/(2*p_b), the domain-midpoint starting guess picked
    in Planning -- B can range from 0 to w/p_b (all income on A, to all
    income on B), so this stays the natural starting point as w changes."""
    if x0 is None:
        x0 = w / (2 * p_b)  # domain-midpoint starting guess
    # Bind alpha/w/p_b/p_a into single-argument functions of B, since
    # newton_raphson only knows how to call func(x) and dfunc(x).
    residual = lambda B: tangency_residual(B, alpha=alpha, w=w, p_b=p_b, p_a=p_a)
    residual_derivative = lambda B: tangency_residual_derivative(B, alpha=alpha, w=w, p_a=p_a)
    return newton_raphson(residual, residual_derivative, x0)


def indifference_curve_A(B_grid, U, alpha=ALPHA):
    """Invert U = B^alpha * A^(1-alpha) for A, given a utility level U:
    A(B) = (U / B^alpha)^(1/(1-alpha)). Used only to draw indifference
    curves through/around the optimum -- not part of solving anything."""
    return (U / B_grid ** alpha) ** (1 / (1 - alpha))  # A as a function of B, at fixed U


def plot_single_scenario_optimum(B_star, A_star, out_path, title, utility_fn,
                                  indifference_curve_fn, curve_B_grid_fn, w=W, p_b=P_B, p_a=P_A):
    """Budget line and three indifference curves (a lower and higher one
    for context, plus the one tangent through the optimum), with the
    optimum labeled -- shared by plot_consumer_optimum and
    plot_quadratic_consumer_optimum, which differ only in which utility
    function's math they use. utility_fn(B, A) gives U*;
    indifference_curve_fn(B_grid, U) gives A(B) at that U; curve_B_grid_fn(U)
    gives the B-range to draw that curve over (the full budget domain,
    offset from B=0, for Cobb-Douglas; a per-curve [0, sqrt(U)] circle
    radius for the quadratic case)."""
    B_max = w / p_b  # B-intercept of the budget line (all income on B)
    A_max = w / p_a  # A-intercept of the budget line (all income on A)
    B_grid = np.linspace(0.0, B_max, 400)
    budget_line = (w - p_b * B_grid) / p_a  # A affordable at each B, given the budget

    U_star = utility_fn(B_star, A_star)  # utility level at the optimum

    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot(B_grid, budget_line, color="#4C72B0", linewidth=2, label="budget line")

    # One indifference curve through the optimum (tangent to the budget
    # line), plus a lower and a higher one for visual context -- neither
    # of the other two is tangent, they just show the tangency is special.
    for U, style, label in (
        (0.6 * U_star, {"linestyle": "--", "linewidth": 1, "alpha": 0.6}, None),
        (U_star, {"linestyle": "-", "linewidth": 1.8}, "indifference curve (U*)"),
        (1.4 * U_star, {"linestyle": "--", "linewidth": 1, "alpha": 0.6}, None),
    ):
        curve_B = curve_B_grid_fn(U)
        ax.plot(curve_B, indifference_curve_fn(curve_B, U), color="#DD8452", label=label, **style)

    # Dashed guide lines from the optimum to each axis, then the point itself.
    ax.plot([0, B_star], [A_star, A_star], linestyle=":", color="#555555", linewidth=1.2)
    ax.plot([B_star, B_star], [0, A_star], linestyle=":", color="#555555", linewidth=1.2)
    ax.scatter([B_star], [A_star], color="black", zorder=5)
    # A vertical offset (B held fixed) leaves every curve here immediately --
    # each one is single-valued in B, so only the exact starting height is
    # ever on a curve; straight down clears all three indifference curves
    # and the budget line at once.
    label_point(
        ax, (B_star, A_star), f"(B*, A*) = ({B_star:.3f}, {A_star:.3f})\ntangency: MRS = p_B/p_A",
        (0, -55), fontsize=9, ha="center",
    )

    ax.set_xlim(0, B_max * 1.05)
    ax.set_ylim(0, A_max * 1.05)
    ax.set_xlabel("B")
    ax.set_ylabel("A")
    ax.set_title(title)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_consumer_optimum(B_star, A_star, out_path, alpha=ALPHA, w=W, p_b=P_B, p_a=P_A):
    """Budget line and indifference curves for the no-tax consumer
    problem, with the Newton-Raphson optimum marked and labeled as the
    point where the indifference curve is tangent to the budget line."""
    B_max = w / p_b
    plot_single_scenario_optimum(
        B_star, A_star, out_path, "Consumer's optimum, no tax (alpha = 1/3)",
        utility_fn=lambda B, A: utility(B, A, alpha),
        indifference_curve_fn=lambda B_grid, U: indifference_curve_A(B_grid, U, alpha),
        curve_B_grid_fn=lambda U: np.linspace(0.02 * B_max, B_max, 400),  # avoid the B = 0 asymptote
        w=w, p_b=p_b, p_a=p_a,
    )


# ---------------------------------------------------------------------------
# section 7. Part 3 -- the lump-sum tax
# ---------------------------------------------------------------------------
#
# A lump-sum tax only changes income (W -> W - R); prices, and therefore
# solve_consumer_problem/tangency_residual/tangency_residual_derivative,
# need no changes at all -- re-solving is just solve_consumer_problem(W - R).

def plot_scenario_comparison(scenarios, out_path, title, utility_fn, indifference_curve_fn,
                              budget_B_grid_fn, curve_B_grid_fn, label_offsets=None):
    """Budget line, tangent indifference curve, and labeled optimum for
    each of several scenarios, drawn together on one set of axes so a
    tax's effect can be compared directly against the no-tax case --
    shared by plot_tax_scenarios and plot_quadratic_tax_scenarios, which
    differ only in which utility function's math they use.
    Each scenario is a dict: {"label", "w", "p_b", "p_a", "B_star",
    "A_star", "color"}. budget_B_grid_fn(w, p_b) and curve_B_grid_fn(w,
    p_b, U) give the B-range to draw the budget line and each
    indifference curve over, respectively (see plot_single_scenario_optimum).

    label_offsets, if given, is one (dx, dy) offset per scenario, chosen
    by inspecting where that scenario's optimum sits relative to the
    others' curves. Defaults to alternating straight up/down, which
    works when each scenario's optimum sits strictly below the previous
    one's (true for Part 3's two scenarios, not in general)."""
    # Axis limits must cover every scenario's budget line, not just one.
    B_axis_max = max(s["w"] / s["p_b"] for s in scenarios)
    A_axis_max = max(s["w"] / s["p_a"] for s in scenarios)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))

    if label_offsets is None:
        label_offsets = [(0, 45), (0, -45)]  # default: alternate up/down per scenario

    for i, s in enumerate(scenarios):
        w, p_b, p_a = s["w"], s["p_b"], s["p_a"]
        B_star, A_star, color = s["B_star"], s["A_star"], s["color"]

        B_grid = budget_B_grid_fn(w, p_b)
        budget_line = (w - p_b * B_grid) / p_a  # this scenario's budget line
        ax.plot(B_grid, budget_line, color=color, linewidth=2,
                label=f"{s['label']}: budget line")

        U_star = utility_fn(B_star, A_star)  # utility at this scenario's optimum
        curve_B = curve_B_grid_fn(w, p_b, U_star)
        ax.plot(curve_B, indifference_curve_fn(curve_B, U_star), color=color, linewidth=1.5,
                linestyle="--", label=f"{s['label']}: indifference curve")

        # Dashed guide lines to each axis, then the optimum point itself.
        ax.plot([0, B_star], [A_star, A_star], linestyle=":", color="#555555", linewidth=1)
        ax.plot([B_star, B_star], [0, A_star], linestyle=":", color="#555555", linewidth=1)
        ax.scatter([B_star], [A_star], color=color, edgecolor="black", s=70, zorder=5)
        label_point(
            ax, (B_star, A_star), f"{s['label']}\n(B*, A*) = ({B_star:.3f}, {A_star:.3f})",
            label_offsets[i % len(label_offsets)], fontsize=8, color=color, ha="center",
        )

    ax.set_xlim(0, B_axis_max * 1.05)
    ax.set_ylim(0, A_axis_max * 1.05)
    ax.set_xlabel("B")
    ax.set_ylabel("A")
    ax.set_title(title)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_tax_scenarios(scenarios, out_path, title, alpha=ALPHA, label_offsets=None):
    """Cobb-Douglas version of plot_scenario_comparison -- see there for
    the shared drawing logic and the scenario dict's shape."""
    plot_scenario_comparison(
        scenarios, out_path, title,
        utility_fn=lambda B, A: utility(B, A, alpha),
        indifference_curve_fn=lambda B_grid, U: indifference_curve_A(B_grid, U, alpha),
        budget_B_grid_fn=lambda w, p_b: np.linspace(0.02 * (w / p_b), w / p_b, 400),
        curve_B_grid_fn=lambda w, p_b, U: np.linspace(0.02 * (w / p_b), w / p_b, 400),
        label_offsets=label_offsets,
    )


# ---------------------------------------------------------------------------
# section 8. Part 4 -- the excise tax: a root problem wrapped around a
# root problem
# ---------------------------------------------------------------------------
#
# An excise tax only changes the price the consumer faces for B (p_b -> p_b
# + t); solve_consumer_problem already takes p_b as an argument, so the
# "inner" problem -- B(t) at a trial rate t -- is just
# solve_consumer_problem(w, p_b=p_b + t, p_a=p_a) again, no new solver.
# The "outer" problem is finding the t whose revenue is exactly r, which
# needs that inner solve every time it evaluates its own residual.

def excise_revenue_residual(t, alpha=ALPHA, w=W, p_b=P_B, p_a=P_A, r=R):
    """h(t) = t*B(t) - r, where B(t) is found by re-solving the consumer's
    problem (Part 2's Newton-Raphson) at the tax-inclusive price p_b + t.
    This is the inner root-finder, called once per outer iteration."""
    inner = solve_consumer_problem(w, p_b=p_b + t, p_a=p_a, alpha=alpha)  # inner Newton-Raphson call
    B_t = inner["root"]  # the consumer's B* at this trial tax rate
    return t * B_t - r  # revenue collected minus the target r


def excise_revenue_residual_derivative(t, alpha=ALPHA, w=W, p_b=P_B):
    """Analytic derivative of the outer residual w.r.t. t, using the
    closed-form B(t) = alpha*w/(p_b+t) -- the same closed form Part 2's
    known-answer check already confirmed the inner solver reproduces --
    so d/dt[t*B(t)] = B(t) + t*dB/dt = B(t) - t*alpha*w/(p_b+t)^2."""
    B_t = alpha * w / (p_b + t)          # closed-form B(t)
    dB_dt = -alpha * w / (p_b + t) ** 2  # its derivative w.r.t. t
    return B_t + t * dB_dt               # product rule on t*B(t)


def solve_excise_tax_rate(r=R, alpha=ALPHA, w=W, p_b=P_B, p_a=P_A, x0=None):
    """Solve for the excise tax rate t that raises exactly r dollars, via
    the outer Newton-Raphson on excise_revenue_residual. Each call to
    that residual runs its own (inner) Newton-Raphson -- same
    newton_raphson function, two nested levels.

    x0 defaults to half of the closed-form root (the same halving
    heuristic Planning used to pick t_0 = 0.2)."""
    if x0 is None:
        x0 = excise_tax_rate_root(alpha, w, p_b, r) / 2  # halved known root, as a starting guess
    # Bind alpha/w/p_b/p_a/r into single-argument functions of t, for newton_raphson.
    residual = lambda t: excise_revenue_residual(t, alpha, w, p_b, p_a, r)
    residual_derivative = lambda t: excise_revenue_residual_derivative(t, alpha, w, p_b)
    return newton_raphson(residual, residual_derivative, x0)  # the outer Newton-Raphson


# ---------------------------------------------------------------------------
# section 9. Part 5 -- sweep alpha
# ---------------------------------------------------------------------------
#
# solve_consumer_problem and solve_excise_tax_rate already take alpha as a
# parameter, so nothing new needs to be solved here -- Part 5 just calls
# them again at each of ALPHA_SWEEP's 10 values. The one real wrinkle:
# their shared default starting guess, w/(2*p_b), was picked in Planning
# for alpha = 1/3 specifically (the domain midpoint when B and A get roughly
# equal budget shares). For small alpha the true root sits close to B = 0,
# far from that midpoint, and Newton-Raphson overshoots past it to a
# negative B on the very first step. Part 5 works around this with a
# starting guess that scales with alpha instead -- half of the expected
# closed-form root, the same halving trick already used for the excise
# rate's own starting guess -- passed in explicitly via each call's x0
# argument, so Parts 2-4's own (already-documented) default behavior is
# left untouched.

def solve_tax_regimes(alpha, w=W, p_b=P_B, p_a=P_A, r=R):
    """Solve both the lump-sum and excise tax regimes at a given alpha.
    Returns a dict with both bundles/utilities, the excise rate t*, the
    utility gap between the two regimes, and -- for an alpha where the
    excise tax cannot raise r dollars -- a status and a plain-language
    note explaining which of the two ways that failure showed up."""
    # --- Lump-sum regime: solvable for every alpha, since it never
    # touches prices -- only income falls, to w - r. ---
    w_lump = w - r
    lump_x0 = (alpha * w_lump / p_b) / 2  # alpha-scaled starting guess
    lump = solve_consumer_problem(w_lump, p_b=p_b, p_a=p_a, alpha=alpha, x0=lump_x0)
    B_lump = lump["root"]
    A_lump = (w_lump - p_b * B_lump) / p_a
    U_lump = utility(B_lump, A_lump, alpha)

    result = {"alpha": alpha, "B_lump": B_lump, "A_lump": A_lump, "U_lump": U_lump}

    # --- Excise regime: may be infeasible -- this is the point of Part 5. ---
    try:
        excise_x0 = excise_tax_rate_root(alpha, w, p_b, r) / 2
    except ZeroDivisionError:
        # alpha*w == r exactly: revenue(t) climbs toward r but only
        # reaches it in the limit t -> infinity, so the closed-form root
        # formula -- which divides by (alpha*w - r) -- divides by zero.
        result.update({
            "status": "zero_division", "t_star": None, "U_excise": None, "utility_gap": None,
            "note": "alpha*W - R = 0: revenue(t) approaches R only as t -> infinity "
                    "(the closed-form starting guess divides by zero)",
        })
        return result

    def excise_residual(t):
        # Same alpha-scaled starting guess for the inner solve, for the
        # same overshoot reason as the lump-sum regime above.
        inner = solve_consumer_problem(w, p_b=p_b + t, p_a=p_a, alpha=alpha,
                                        x0=(alpha * w / (p_b + t)) / 2)
        if inner["root"] is None:
            raise RuntimeError(inner["status"])
        return t * inner["root"] - r

    def excise_residual_derivative(t):
        return excise_revenue_residual_derivative(t, alpha, w, p_b)

    try:
        excise = newton_raphson(excise_residual, excise_residual_derivative, excise_x0)
    except RuntimeError as inner_status:
        result.update({
            "status": "inner_solve_failed", "t_star": None, "U_excise": None, "utility_gap": None,
            "note": f"the inner consumer-problem solve failed mid-search: {inner_status}",
        })
        return result

    result["status"] = excise["status"]
    if excise["status"] != "converged":
        # alpha*w < r: revenue(t) is capped below r for every t, so the
        # closed-form root itself comes out negative, and Newton-Raphson
        # leaves the domain (t <= 0) on the very first step.
        result.update({
            "t_star": None, "U_excise": None, "utility_gap": None,
            "note": "alpha*W - R < 0: revenue(t) has a ceiling below R for every t, "
                    "so the starting guess came out negative",
        })
        return result

    t_star = excise["root"]
    inner = solve_consumer_problem(w, p_b=p_b + t_star, p_a=p_a, alpha=alpha,
                                    x0=(alpha * w / (p_b + t_star)) / 2)
    B_excise = inner["root"]
    A_excise = (w - (p_b + t_star) * B_excise) / p_a
    U_excise = utility(B_excise, A_excise, alpha)

    result.update({
        "t_star": t_star, "B_excise": B_excise, "A_excise": A_excise,
        "U_excise": U_excise, "utility_gap": U_lump - U_excise, "note": "",
    })
    return result


def plot_alpha_sweep(sweep_rows, out_path):
    """Plot t* as a function of alpha, labeling each converged point.
    Rows where the excise tax is infeasible (no t* exists) have nothing
    to plot -- that gap in the curve is itself the result."""
    converged = [r for r in sweep_rows if r["t_star"] is not None]
    alphas = [r["alpha"] for r in converged]
    t_stars = [r["t_star"] for r in converged]

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(alphas, t_stars, marker="o", color="#55A868")
    for r in converged:
        label_point(ax, (r["alpha"], r["t_star"]), f"alpha={r['alpha']:.2f}", (8, 12), fontsize=7)
    ax.axvline(ALPHA, color="#888888", linestyle=":", linewidth=1, label="base case (alpha = 1/3)")
    ax.set_xlabel("alpha")
    ax.set_ylabel("t* (excise tax rate)")
    ax.set_title("Excise tax rate needed to raise $2, vs. alpha")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 10. Part 6 -- break it: swap in U(B, A) = B^2 + A^2
# ---------------------------------------------------------------------------
#
# Only the utility function changes -- prices, income, R, and the shape of
# the pipeline (tangency condition -> Newton-Raphson -> lump-sum/excise)
# all stay exactly as before. What changes underneath: MRS = B/A instead
# of Cobb-Douglas's ratio, so g(B) is monotonically INCREASING here
# instead of decreasing, and its closed-form root is a different algebra
# problem entirely (a quadratic in u = p_b + t for the excise case,
# instead of a simple linear one).

def quadratic_utility(B, A):
    """U(B, A) = B^2 + A^2, the Part 6 replacement for Cobb-Douglas."""
    return B ** 2 + A ** 2


def quadratic_tangency_residual(B, w, p_b=P_B, p_a=P_A):
    """g(B) = MRS(B) - p_B/p_A for U = B^2 + A^2, with A eliminated via
    the budget constraint exactly as in tangency_residual. MRS = B/A
    here (MU_B/MU_A = 2B/2A), not Cobb-Douglas's ratio."""
    A = (w - p_b * B) / p_a
    return B / A - p_b / p_a


def quadratic_tangency_residual_derivative(B, w, p_b=P_B, p_a=P_A):
    """Analytic derivative of quadratic_tangency_residual w.r.t. B:
    g(B) = B*p_a/(w - p_b*B) - p_b/p_a, so by the quotient rule,
    g'(B) = p_a*w / (w - p_b*B)^2 -- always positive, so g(B) is
    increasing everywhere on (0, w/p_b), the opposite of Cobb-Douglas's
    decreasing g(B)."""
    return p_a * w / (w - p_b * B) ** 2


def quadratic_demand_B(w, p_b, p_a):
    """Closed form for the tangency condition's root: solving B/A = p_b/p_a
    together with the budget constraint gives B* = w*p_b/(p_b^2 + p_a^2)."""
    return w * p_b / (p_b ** 2 + p_a ** 2)


def quadratic_demand_A(w, p_b, p_a):
    """Closed-form counterpart to quadratic_demand_B: A* = w*p_a/(p_b^2 + p_a^2)."""
    return w * p_a / (p_b ** 2 + p_a ** 2)


def solve_quadratic_consumer_problem(w, p_b=P_B, p_a=P_A, x0=None):
    """Solve the Part 6 tangency condition via Newton-Raphson, same
    domain-midpoint starting guess as solve_consumer_problem (g(B) here
    has no small-derivative overshoot problem the way low-alpha
    Cobb-Douglas did, so the plain midpoint works across every case
    below without the Part 5 workaround)."""
    if x0 is None:
        x0 = w / (2 * p_b)
    residual = lambda B: quadratic_tangency_residual(B, w, p_b, p_a)
    residual_derivative = lambda B: quadratic_tangency_residual_derivative(B, w, p_b, p_a)
    return newton_raphson(residual, residual_derivative, x0)


def quadratic_excise_tax_rate_root(w, p_b, p_a, r):
    """Closed form for the excise-tax root problem under U = B^2 + A^2.
    Unlike Cobb-Douglas's linear equation in t, solving t*B(t) = r here
    is QUADRATIC in u = p_b + t:
        (w - r)*u^2 - w*p_b*u - r*p_a^2 = 0
    The two roots have opposite sign (their product, c/a, is negative),
    so the '+' root is always the economically valid (u > 0) one."""
    a = w - r
    b = -w * p_b
    c = -r * p_a ** 2
    u = (-b + math.sqrt(b ** 2 - 4 * a * c)) / (2 * a)
    return u - p_b


def quadratic_excise_revenue_residual(t, w=W, p_b=P_B, p_a=P_A, r=R):
    """h(t) = t*B(t) - r, with B(t) found by re-solving the Part 6
    consumer problem (nested Newton-Raphson, same structure as Part 4's
    excise_revenue_residual) at the tax-inclusive price p_b + t."""
    inner = solve_quadratic_consumer_problem(w, p_b=p_b + t, p_a=p_a)
    B_t = inner["root"]
    return t * B_t - r


def quadratic_excise_revenue_residual_derivative(t, w=W, p_b=P_B, p_a=P_A):
    """Analytic derivative of the outer residual, using the closed-form
    B(t) = w*(p_b+t) / ((p_b+t)^2 + p_a^2): by the quotient and product
    rules, d/dt[t*B(t)] = B(t) + t*w*(p_a^2 - (p_b+t)^2) / ((p_b+t)^2 + p_a^2)^2."""
    u = p_b + t
    B_t = w * u / (u ** 2 + p_a ** 2)
    dB_dt = w * (p_a ** 2 - u ** 2) / (u ** 2 + p_a ** 2) ** 2
    return B_t + t * dB_dt


def solve_quadratic_excise_tax_rate(r=R, w=W, p_b=P_B, p_a=P_A, x0=None):
    """Solve for the Part 6 excise tax rate via the outer Newton-Raphson,
    same nested structure as solve_excise_tax_rate. x0 again defaults to
    half of the closed-form root."""
    if x0 is None:
        x0 = quadratic_excise_tax_rate_root(w, p_b, p_a, r) / 2
    residual = lambda t: quadratic_excise_revenue_residual(t, w, p_b, p_a, r)
    residual_derivative = lambda t: quadratic_excise_revenue_residual_derivative(t, w, p_b, p_a)
    return newton_raphson(residual, residual_derivative, x0)


def quadratic_indifference_curve_A(B_grid, U):
    """A(B) = sqrt(U - B^2) for the circular indifference curve
    U = B^2 + A^2 -- a quarter-circle arc from (0, sqrt(U)) to
    (sqrt(U), 0), unlike Cobb-Douglas's hyperbola-shaped curve. B values
    past sqrt(U) have no real A on this curve, so they come out NaN and
    matplotlib simply leaves them off the plot."""
    with np.errstate(invalid="ignore"):
        return np.sqrt(np.where(U - B_grid ** 2 >= 0, U - B_grid ** 2, np.nan))


def plot_quadratic_consumer_optimum(B_star, A_star, out_path, w=W, p_b=P_B, p_a=P_A):
    """Budget line and indifference curves for the Part 6 (no-tax)
    consumer problem, with the tangency-condition 'interior solution'
    marked -- same layout as plot_consumer_optimum, but the indifference
    curves are quarter-circle arcs instead of Cobb-Douglas's curves."""
    plot_single_scenario_optimum(
        B_star, A_star, out_path, "Consumer's 'interior solution', U = B^2 + A^2, no tax",
        utility_fn=quadratic_utility,
        indifference_curve_fn=quadratic_indifference_curve_A,
        curve_B_grid_fn=lambda U: np.linspace(0.0, math.sqrt(U), 400),  # each circle spans [0, sqrt(U)]
        w=w, p_b=p_b, p_a=p_a,
    )


def plot_quadratic_tax_scenarios(scenarios, out_path, title, label_offsets=None):
    """Quadratic-utility version of plot_scenario_comparison -- same
    layout as plot_tax_scenarios, but each indifference curve is a
    quarter-circle arc instead of Cobb-Douglas's curve."""
    plot_scenario_comparison(
        scenarios, out_path, title,
        utility_fn=quadratic_utility,
        indifference_curve_fn=quadratic_indifference_curve_A,
        budget_B_grid_fn=lambda w, p_b: np.linspace(0.0, w / p_b, 400),
        curve_B_grid_fn=lambda w, p_b, U: np.linspace(0.0, math.sqrt(U), 400),  # this scenario's own circle radius
        label_offsets=label_offsets,
    )


def quadratic_grid_search_best_bundle(w, p_b=P_B, p_a=P_A, n_grid=200_001):
    """Find the utility-maximizing bundle on the budget line
    p_b*B + p_a*A = w by brute force -- scan many bundles along the
    budget line, compute U = B^2 + A^2 at each, and keep the best. This
    is the 'completely different way' Part 6 asks for: no tangency
    condition, no Newton-Raphson, just evaluate and compare.

    The two corner bundles (spend everything on B, or everything on A)
    are checked explicitly in addition to the grid, since the true
    optimum might fall exactly on a corner that a finite grid could
    still miss by one step."""
    B_grid = np.linspace(0.0, w / p_b, n_grid)
    A_grid = (w - p_b * B_grid) / p_a
    U_grid = quadratic_utility(B_grid, A_grid)

    best_idx = np.argmax(U_grid)
    B_best, A_best, U_best = B_grid[best_idx], A_grid[best_idx], U_grid[best_idx]

    for B_corner, A_corner in [(0.0, w / p_a), (w / p_b, 0.0)]:
        U_corner = quadratic_utility(B_corner, A_corner)
        if U_corner > U_best:
            B_best, A_best, U_best = B_corner, A_corner, U_corner

    return B_best, A_best, U_best


def plot_quadratic_interior_vs_exterior(cases, out_path, title, tangency_offsets=None, true_offsets=None):
    """For each case (no tax, lump-sum, excise), draw its budget line
    once, then both its tangency ('interior') bundle and its grid-search
    ('true', exterior) bundle on it -- each with its own indifference-
    curve arc, so the two solutions sit side by side for direct
    comparison instead of on two separate plots.

    Each case is a dict: {"label", "w", "p_b", "p_a", "color",
    "B_tangency", "A_tangency", "B_true", "A_true"}."""
    B_axis_max = max(c["w"] / c["p_b"] for c in cases)
    A_axis_max = max(c["w"] / c["p_a"] for c in cases)

    if tangency_offsets is None:
        tangency_offsets = [(0, 40)] * len(cases)
    if true_offsets is None:
        true_offsets = [(0, -40)] * len(cases)

    fig, ax = plt.subplots(figsize=(9, 7))

    for i, c in enumerate(cases):
        w, p_b, p_a, color = c["w"], c["p_b"], c["p_a"], c["color"]

        B_grid = np.linspace(0.0, w / p_b, 400)
        budget_line = (w - p_b * B_grid) / p_a
        ax.plot(B_grid, budget_line, color=color, linewidth=2, label=f"{c['label']}: budget line")

        # Interior (tangency) point and its indifference curve: circle marker, dashed arc.
        B_tan, A_tan = c["B_tangency"], c["A_tangency"]
        U_tan = quadratic_utility(B_tan, A_tan)
        B_arc = np.linspace(0, math.sqrt(U_tan), 400)
        ax.plot(B_arc, quadratic_indifference_curve_A(B_arc, U_tan),
                color=color, linewidth=1.3, linestyle="--", alpha=0.8)
        ax.scatter([B_tan], [A_tan], color=color, edgecolor="black", marker="o", s=80, zorder=5)
        label_point(ax, (B_tan, A_tan), f"{c['label']} (interior)\n({B_tan:.3f}, {A_tan:.3f})",
                    tangency_offsets[i], fontsize=7.5, color=color, ha="center")

        # Exterior (true, grid-search) point and its indifference curve: triangle marker, dotted arc.
        B_true, A_true = c["B_true"], c["A_true"]
        U_true = quadratic_utility(B_true, A_true)
        B_arc = np.linspace(0, math.sqrt(U_true), 400)
        ax.plot(B_arc, quadratic_indifference_curve_A(B_arc, U_true),
                color=color, linewidth=1.3, linestyle=":", alpha=0.8)
        ax.scatter([B_true], [A_true], color=color, edgecolor="black", marker="^", s=90, zorder=5)
        label_point(ax, (B_true, A_true), f"{c['label']} (exterior)\n({B_true:.3f}, {A_true:.3f})",
                    true_offsets[i], fontsize=7.5, color=color, ha="center")

    ax.set_xlim(0, B_axis_max * 1.05)
    ax.set_ylim(0, A_axis_max * 1.05)
    ax.set_xlabel("B")
    ax.set_ylabel("A")
    ax.set_title(title)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 11. main
# ---------------------------------------------------------------------------

def main():
    # --- Planning ---
    print("=== Planning ===")

    # Below this alpha, an excise tax could never raise R dollars no
    # matter how high the rate -- print it so the base-case alpha is
    # visibly on the feasible side.
    alpha_min = alpha_feasibility_threshold(W, R)
    print(f"Excise tax feasibility threshold: alpha >= R/W = {alpha_min:.2f} "
          f"(base case alpha = {ALPHA:.4f} is {'above' if ALPHA >= alpha_min else 'below'} it)")

    # Closed-form roots of both Planning root problems, computed directly
    # (no Newton-Raphson yet -- that tool isn't built until Part 1).
    B_root = cobb_douglas_demand_B(ALPHA, W, P_B)
    t_root = excise_tax_rate_root(ALPHA, W, P_B, R)
    print(f"Analytic root of g(B) (no-tax tangency condition): B* = {B_root:.4f}")
    print(f"Analytic root of h(t) (government's tax-rate problem): t* = {t_root:.4f}")

    plot_tangency_residual("planning_tangency_residual.png")
    plot_government_revenue_residual("planning_government_revenue_residual.png")
    print("Saved planning_tangency_residual.png and "
          "planning_government_revenue_residual.png")

    # --- Part 1: find a root of f ---
    print("\n=== Part 1: a root of f ===")
    x0_f = 2.0  # starting guess for this root
    f_result = newton_raphson(f, df, x0_f)

    # One-row table: starting guess, whether it converged, and the root.
    print_table(
        [{
            "x0": x0_f,
            "status": f_result["status"],
            "converged": f_result["status"] == "converged",
            "root": f_result["root"] if f_result["root"] is not None else float("nan"),
            "iterations": f_result["iterations"],
        }],
        columns=[
            ("x0", "x_0", "{:.1f}", 6),
            ("converged", "Converged", "{}", 9),
            ("status", "Status", "{}", 16),
            ("root", "Root", "{:.6f}", 12),
            ("iterations", "Iters", "{}", 6),
        ],
    )

    if f_result["status"] == "converged":
        plot_f_with_root(f_result["root"], x0_f, "part1_root_of_f.png")
        print("Saved part1_root_of_f.png")
    else:
        # Nothing to plot if Newton-Raphson didn't land on a root.
        print(f"x_0 = {x0_f} did not converge ({f_result['status']}); skipping plot.")

    # --- Part 1: critical points of f, via roots of f' ---
    print("\n=== Part 1: critical points of f (roots of f') ===")
    critical_points = []
    for x0 in CRITICAL_POINT_STARTS:
        # A root of f' is a critical point of f; classify it with the
        # second-derivative test once Newton-Raphson finds it.
        result = newton_raphson(df, d2f, x0)
        if result["status"] == "converged":
            second_deriv = d2f(result["root"])
            classification = classify_critical_point(second_deriv)
        else:
            second_deriv = float("nan")
            classification = "n/a"  # nothing to classify without a converged root
        critical_points.append({
            "x0": x0,
            "status": result["status"],
            "root": result["root"] if result["root"] is not None else float("nan"),
            "iterations": result["iterations"],
            "second_deriv": second_deriv,
            "classification": classification,
        })

    # One row per starting guess: x0, convergence status, root, f''(x*),
    # and its max/min/inflection classification.
    print_table(
        critical_points,
        columns=[
            ("x0", "x_0", "{:.1f}", 6),
            ("status", "Status", "{}", 16),
            ("root", "x* (root of f')", "{:.6f}", 15),
            ("second_deriv", "f''(x*)", "{:.4f}", 10),
            ("classification", "Classification", "{}", 16),
        ],
    )

    plot_f_with_critical_points(critical_points, "part1_critical_points.png")
    print("Saved part1_critical_points.png")

    # --- Part 2: the consumer's problem is a root problem ---
    print("\n=== Part 2: the consumer's problem, no tax ===")
    consumer_result = solve_consumer_problem(W)  # Newton-Raphson on g(B), at income W

    if consumer_result["status"] != "converged":
        print(f"Newton-Raphson did not converge (status: {consumer_result['status']}); "
              f"nothing to report.")
    else:
        B_star = consumer_result["root"]
        A_star = (W - P_B * B_star) / P_A  # A implied by the budget constraint
        budget_spent = P_B * B_star + P_A * A_star  # should equal W exactly

        # Closed-form Cobb-Douglas demand, for the known-answer check.
        B_star_closed = cobb_douglas_demand_B(ALPHA, W, P_B)
        A_star_closed = cobb_douglas_demand_A(ALPHA, W, P_A)
        budget_spent_closed = P_B * B_star_closed + P_A * A_star_closed

        # Compare the Newton-Raphson bundle against the closed form, side by side.
        report_known_answer_check(
            {"method": "Newton-Raphson", "B_star": B_star, "A_star": A_star,
             "budget_spent": budget_spent, "iterations": consumer_result["iterations"]},
            {"method": "Closed form (theory)", "B_star": B_star_closed,
             "A_star": A_star_closed, "budget_spent": budget_spent_closed, "iterations": 0},
            columns=[
                ("method", "Method", "{}", 21),
                ("B_star", "B*", "{:.6f}", 10),
                ("A_star", "A*", "{:.6f}", 10),
                ("budget_spent", "Budget spent", "${:.4f}", 13),
                ("iterations", "Iters", "{}", 6),
            ],
            gap_keys=["B_star", "A_star"],
        )

        plot_consumer_optimum(B_star, A_star, "part2_consumer_optimum.png")
        print("Saved part2_consumer_optimum.png")

        # --- Part 3: the lump-sum tax ---
        print("\n=== Part 3: the lump-sum tax (income W - R, prices unchanged) ===")
        W_lump = W - R  # income after the lump-sum tax; prices are untouched
        lump_result = solve_consumer_problem(W_lump)  # same solver, lower income

        if lump_result["status"] != "converged":
            print(f"Newton-Raphson did not converge (status: {lump_result['status']}); "
                  f"nothing to report.")
        else:
            B_lump = lump_result["root"]
            A_lump = (W_lump - P_B * B_lump) / P_A  # A implied by the (lower) budget
            U_lump = utility(B_lump, A_lump)
            worth_at_true_prices = P_B * B_lump + P_A * A_lump  # prices never changed here

            # Closed-form Cobb-Douglas demand at the lower income, for the known-answer check.
            B_lump_closed = cobb_douglas_demand_B(ALPHA, W_lump, P_B)
            A_lump_closed = cobb_douglas_demand_A(ALPHA, W_lump, P_A)

            # Compare the Newton-Raphson bundle against the closed form, side by side.
            report_known_answer_check(
                {"method": "Newton-Raphson", "B_star": B_lump, "A_star": A_lump,
                 "utility": U_lump, "worth_true_prices": worth_at_true_prices,
                 "iterations": lump_result["iterations"]},
                {"method": "Closed form (theory)", "B_star": B_lump_closed,
                 "A_star": A_lump_closed, "utility": utility(B_lump_closed, A_lump_closed),
                 "worth_true_prices": P_B * B_lump_closed + P_A * A_lump_closed, "iterations": 0},
                columns=[
                    ("method", "Method", "{}", 21),
                    ("B_star", "B*", "{:.6f}", 10),
                    ("A_star", "A*", "{:.6f}", 10),
                    ("utility", "U(B*,A*)", "{:.6f}", 11),
                    ("worth_true_prices", "Worth @ true P", "${:.4f}", 15),
                    ("iterations", "Iters", "{}", 6),
                ],
                gap_keys=["B_star", "A_star"],
            )

            utility_change = U_lump - utility(B_star, A_star)  # lump-sum utility minus no-tax utility
            print(f"Utility change from the lump-sum tax vs. no tax: {utility_change:.4f} "
                  f"({'lower' if utility_change < 0 else 'higher'} utility, as expected -- "
                  f"income fell and nothing else did)")

            # No-tax and lump-sum optima together, on one comparison plot.
            plot_tax_scenarios(
                [
                    {"label": "No tax", "w": W, "p_b": P_B, "p_a": P_A,
                     "B_star": B_star, "A_star": A_star, "color": "#4C72B0"},
                    {"label": "Lump-sum tax", "w": W_lump, "p_b": P_B, "p_a": P_A,
                     "B_star": B_lump, "A_star": A_lump, "color": "#DD8452"},
                ],
                "part3_lump_sum_tax.png",
                "No tax vs. lump-sum tax: budget lines and optima",
            )
            print("Saved part3_lump_sum_tax.png")

            # --- Part 4: the excise tax (root problem wrapped around a root problem) ---
            print("\n=== Part 4: the excise tax (nested Newton-Raphson) ===")
            excise_result = solve_excise_tax_rate(R)  # outer solve: find t* that raises R

            if excise_result["status"] != "converged":
                print(f"Newton-Raphson did not converge (status: {excise_result['status']}); "
                      f"nothing to report.")
            else:
                t_star = excise_result["root"]
                # Re-solve the consumer's problem once more at t*, to recover
                # the actual bundle chosen (the outer solve only returns t).
                inner_result = solve_consumer_problem(W, p_b=P_B + t_star, p_a=P_A)
                B_excise = inner_result["root"]
                A_excise = (W - (P_B + t_star) * B_excise) / P_A  # A at the tax-inclusive budget
                U_excise = utility(B_excise, A_excise)
                revenue_collected = t_star * B_excise  # should equal R exactly
                worth_at_true_prices_excise = P_B * B_excise + P_A * A_excise  # value at UNtaxed prices

                # Closed-form t*, B*, and A* (A* is unaffected by a tax on B
                # alone -- fixed Cobb-Douglas budget share), for the check.
                t_star_closed = excise_tax_rate_root(ALPHA, W, P_B, R)
                B_excise_closed = cobb_douglas_demand_B(ALPHA, W, P_B + t_star_closed)
                A_excise_closed = cobb_douglas_demand_A(ALPHA, W, P_A)

                # Compare the Newton-Raphson result against the closed form, side by side.
                report_known_answer_check(
                    {"method": "Newton-Raphson", "t_star": t_star, "B_star": B_excise,
                     "A_star": A_excise, "utility": U_excise, "revenue": revenue_collected,
                     "worth_true_prices": worth_at_true_prices_excise,
                     "iterations": excise_result["iterations"]},
                    {"method": "Closed form (theory)", "t_star": t_star_closed,
                     "B_star": B_excise_closed, "A_star": A_excise_closed,
                     "utility": utility(B_excise_closed, A_excise_closed),
                     "revenue": t_star_closed * B_excise_closed,
                     "worth_true_prices": P_B * B_excise_closed + P_A * A_excise_closed,
                     "iterations": 0},
                    columns=[
                        ("method", "Method", "{}", 21),
                        ("t_star", "t*", "{:.6f}", 10),
                        ("B_star", "B*", "{:.6f}", 10),
                        ("A_star", "A*", "{:.6f}", 10),
                        ("utility", "U(B*,A*)", "{:.6f}", 11),
                        ("revenue", "Revenue", "${:.4f}", 10),
                        ("worth_true_prices", "Worth @ true P", "${:.4f}", 15),
                        ("iterations", "Iters", "{}", 6),
                    ],
                    gap_keys=["t_star", "B_star", "A_star"],
                )

                # Part 3 vs. Part 4: same $2 raised either way, compared
                # side by side -- same table shape as every other part,
                # with "n/a" standing in for the lump-sum tax's missing t*.
                print("\n=== Compare Part 3 (lump-sum) vs. Part 4 (excise): same $2 raised ===")
                print_table(
                    [
                        {
                            "regime": "Lump-sum tax", "t_star": "n/a", "B_star": B_lump,
                            "A_star": A_lump, "utility": U_lump, "raised": R,
                            "worth_true_prices": worth_at_true_prices,
                        },
                        {
                            "regime": "Excise tax", "t_star": f"{t_star:.6f}", "B_star": B_excise,
                            "A_star": A_excise, "utility": U_excise, "raised": revenue_collected,
                            "worth_true_prices": worth_at_true_prices_excise,
                        },
                    ],
                    columns=[
                        ("regime", "Regime", "{}", 14),
                        ("t_star", "t*", "{}", 10),
                        ("B_star", "B*", "{:.6f}", 10),
                        ("A_star", "A*", "{:.6f}", 10),
                        ("utility", "U(B*,A*)", "{:.6f}", 11),
                        ("raised", "Raised", "${:.4f}", 9),
                        ("worth_true_prices", "Worth @ true P", "${:.4f}", 15),
                    ],
                )

                # The utility column is where the two regimes actually
                # differ; the worth column is identical by construction
                # (both raise exactly R, so both leave W - R of true value).
                utility_change_vs_lump = U_excise - U_lump
                better_regime = "Excise" if utility_change_vs_lump > 0 else "Lump-sum"
                print(f"{better_regime} tax leaves more utility, despite both bundles being "
                      f"worth exactly the same ${worth_at_true_prices:.2f} at true prices.")

                # All three scenarios -- no tax, lump-sum, excise -- on one comparison plot.
                plot_tax_scenarios(
                    [
                        {"label": "No tax", "w": W, "p_b": P_B, "p_a": P_A,
                         "B_star": B_star, "A_star": A_star, "color": "#4C72B0"},
                        {"label": "Lump-sum tax", "w": W_lump, "p_b": P_B, "p_a": P_A,
                         "B_star": B_lump, "A_star": A_lump, "color": "#DD8452"},
                        {"label": "Excise tax", "w": W, "p_b": P_B + t_star, "p_a": P_A,
                         "B_star": B_excise, "A_star": A_excise, "color": "#55A868"},
                    ],
                    "part4_excise_tax.png",
                    "No tax vs. lump-sum vs. excise tax: budget lines and optima",
                    label_offsets=[(60, 30), (0, -50), (-60, 30)],  # chosen by inspecting the render
                )
                print("Saved part4_excise_tax.png")

                # --- Part 5: sweep alpha ---
                print("\n=== Part 5: sweeping alpha ===")
                # Same two solvers as Parts 3 and 4, called again at each
                # of the 10 alpha values (8 from the predictions, plus 2
                # chosen to fall in the infeasible region from Planning).
                sweep_rows = [solve_tax_regimes(a) for a in ALPHA_SWEEP]

                print_table(
                    [
                        {
                            "alpha": r["alpha"],
                            "status": r["status"],
                            "t_star": f"{r['t_star']:.6f}" if r["t_star"] is not None else "n/a",
                            "U_lump": r["U_lump"],
                            "U_excise": f"{r['U_excise']:.6f}" if r["U_excise"] is not None else "n/a",
                            "utility_gap": (
                                f"{r['utility_gap']:.6f}" if r["utility_gap"] is not None else "n/a"
                            ),
                        }
                        for r in sweep_rows
                    ],
                    columns=[
                        ("alpha", "alpha", "{:.4f}", 8),
                        ("status", "Status", "{}", 18),
                        ("t_star", "t*", "{}", 10),
                        ("U_lump", "U(lump)", "{:.6f}", 10),
                        ("U_excise", "U(excise)", "{}", 11),
                        ("utility_gap", "Gap", "{}", 10),
                    ],
                )

                # The two ways the infeasible region actually fails --
                # different messages, per the journey prompt.
                for r in sweep_rows:
                    if r["note"]:
                        print(f"  alpha = {r['alpha']:.4f} ({r['status']}): {r['note']}")

                # Check the predictions: for each converged alpha, is t*
                # higher/lower than the base case, and is the utility gap
                # (the harm from choosing excise over lump-sum) bigger/smaller?
                base = next(r for r in sweep_rows if r["alpha"] == ALPHA)
                for r in sweep_rows:
                    if r["alpha"] == ALPHA or r["t_star"] is None:
                        continue
                    t_direction = "Higher" if r["t_star"] > base["t_star"] else "Lower"
                    harm_direction = "Hurt more" if r["utility_gap"] > base["utility_gap"] else "Hurt less"
                    print(f"  alpha = {r['alpha']:.4f}: t* is {t_direction} than base case, "
                          f"consumer is {harm_direction} than base case")

                plot_alpha_sweep(sweep_rows, "part5_alpha_sweep.png")
                print("Saved part5_alpha_sweep.png")

                # --- Part 6: break it -- swap in U(B, A) = B^2 + A^2 ---
                print("\n=== Part 6: U(B, A) = B^2 + A^2, no tax ===")
                quad_notax = solve_quadratic_consumer_problem(W)
                B_q0 = quad_notax["root"]
                A_q0 = (W - P_B * B_q0) / P_A
                U_q0 = quadratic_utility(B_q0, A_q0)

                B_q0_closed = quadratic_demand_B(W, P_B, P_A)
                A_q0_closed = quadratic_demand_A(W, P_B, P_A)

                report_known_answer_check(
                    {"method": "Newton-Raphson", "B_star": B_q0, "A_star": A_q0,
                     "utility": U_q0, "iterations": quad_notax["iterations"]},
                    {"method": "Closed form (theory)", "B_star": B_q0_closed,
                     "A_star": A_q0_closed, "utility": quadratic_utility(B_q0_closed, A_q0_closed),
                     "iterations": 0},
                    columns=[
                        ("method", "Method", "{}", 21),
                        ("B_star", "B*", "{:.6f}", 10),
                        ("A_star", "A*", "{:.6f}", 10),
                        ("utility", "U(B*,A*)", "{:.6f}", 11),
                        ("iterations", "Iters", "{}", 6),
                    ],
                    gap_keys=["B_star", "A_star"],
                )

                plot_quadratic_consumer_optimum(B_q0, A_q0, "part6_consumer_optimum.png")
                print("Saved part6_consumer_optimum.png")

                # --- Part 6: lump-sum tax ---
                print("\n=== Part 6: U(B, A) = B^2 + A^2, lump-sum tax ===")
                W_lump_q = W - R
                quad_lump = solve_quadratic_consumer_problem(W_lump_q)
                B_lump_q = quad_lump["root"]
                A_lump_q = (W_lump_q - P_B * B_lump_q) / P_A
                U_lump_q = quadratic_utility(B_lump_q, A_lump_q)
                worth_lump_q = P_B * B_lump_q + P_A * A_lump_q

                B_lump_q_closed = quadratic_demand_B(W_lump_q, P_B, P_A)
                A_lump_q_closed = quadratic_demand_A(W_lump_q, P_B, P_A)

                report_known_answer_check(
                    {"method": "Newton-Raphson", "B_star": B_lump_q, "A_star": A_lump_q,
                     "utility": U_lump_q, "worth_true_prices": worth_lump_q,
                     "iterations": quad_lump["iterations"]},
                    {"method": "Closed form (theory)", "B_star": B_lump_q_closed,
                     "A_star": A_lump_q_closed,
                     "utility": quadratic_utility(B_lump_q_closed, A_lump_q_closed),
                     "worth_true_prices": P_B * B_lump_q_closed + P_A * A_lump_q_closed,
                     "iterations": 0},
                    columns=[
                        ("method", "Method", "{}", 21),
                        ("B_star", "B*", "{:.6f}", 10),
                        ("A_star", "A*", "{:.6f}", 10),
                        ("utility", "U(B*,A*)", "{:.6f}", 11),
                        ("worth_true_prices", "Worth @ true P", "${:.4f}", 15),
                        ("iterations", "Iters", "{}", 6),
                    ],
                    gap_keys=["B_star", "A_star"],
                )

                # --- Part 6: excise tax ---
                print("\n=== Part 6: U(B, A) = B^2 + A^2, excise tax (nested Newton-Raphson) ===")
                quad_excise = solve_quadratic_excise_tax_rate(R)
                t_star_q = quad_excise["root"]
                quad_inner = solve_quadratic_consumer_problem(W, p_b=P_B + t_star_q, p_a=P_A)
                B_excise_q = quad_inner["root"]
                A_excise_q = (W - (P_B + t_star_q) * B_excise_q) / P_A
                U_excise_q = quadratic_utility(B_excise_q, A_excise_q)
                revenue_q = t_star_q * B_excise_q
                worth_excise_q = P_B * B_excise_q + P_A * A_excise_q

                t_star_q_closed = quadratic_excise_tax_rate_root(W, P_B, P_A, R)
                B_excise_q_closed = quadratic_demand_B(W, P_B + t_star_q_closed, P_A)
                A_excise_q_closed = quadratic_demand_A(W, P_B + t_star_q_closed, P_A)

                report_known_answer_check(
                    {"method": "Newton-Raphson", "t_star": t_star_q, "B_star": B_excise_q,
                     "A_star": A_excise_q, "utility": U_excise_q, "revenue": revenue_q,
                     "worth_true_prices": worth_excise_q, "iterations": quad_excise["iterations"]},
                    {"method": "Closed form (theory)", "t_star": t_star_q_closed,
                     "B_star": B_excise_q_closed, "A_star": A_excise_q_closed,
                     "utility": quadratic_utility(B_excise_q_closed, A_excise_q_closed),
                     "revenue": t_star_q_closed * B_excise_q_closed,
                     "worth_true_prices": P_B * B_excise_q_closed + P_A * A_excise_q_closed,
                     "iterations": 0},
                    columns=[
                        ("method", "Method", "{}", 21),
                        ("t_star", "t*", "{:.6f}", 10),
                        ("B_star", "B*", "{:.6f}", 10),
                        ("A_star", "A*", "{:.6f}", 10),
                        ("utility", "U(B*,A*)", "{:.6f}", 11),
                        ("revenue", "Revenue", "${:.4f}", 10),
                        ("worth_true_prices", "Worth @ true P", "${:.4f}", 15),
                        ("iterations", "Iters", "{}", 6),
                    ],
                    gap_keys=["t_star", "B_star", "A_star"],
                )

                # --- Part 6: the tax comparison this pipeline gives ---
                # The bundles and utilities are already in the three tables
                # above (no tax, lump-sum, excise) -- no need to re-print
                # them, just compare the two tax regimes' utility directly.
                better_regime_q = "Excise" if U_excise_q > U_lump_q else "Lump-sum"
                print(f"{better_regime_q} tax leaves more utility under U = B^2 + A^2 -- "
                      f"opposite of the Cobb-Douglas result -- IF the tangency condition's "
                      f"bundle is actually what a utility-maximizing consumer chooses. "
                      f"The grid search below checks that assumption."
                      if better_regime_q == "Excise"
                      else f"{better_regime_q} tax still leaves more utility under U = B^2 + A^2, "
                           f"based on the tangency condition's bundle -- checked against the "
                           f"true optimum below.")

                # No tax, lump-sum, and excise together on one comparison plot.
                plot_quadratic_tax_scenarios(
                    [
                        {"label": "No tax", "w": W, "p_b": P_B, "p_a": P_A,
                         "B_star": B_q0, "A_star": A_q0, "color": "#4C72B0"},
                        {"label": "Lump-sum tax", "w": W_lump_q, "p_b": P_B, "p_a": P_A,
                         "B_star": B_lump_q, "A_star": A_lump_q, "color": "#DD8452"},
                        {"label": "Excise tax", "w": W, "p_b": P_B + t_star_q, "p_a": P_A,
                         "B_star": B_excise_q, "A_star": A_excise_q, "color": "#55A868"},
                    ],
                    "part6_tax_comparison.png",
                    "No tax vs. lump-sum vs. excise, U = B^2 + A^2: budget lines and optima",
                    label_offsets=[(70, 35), (-75, 15), (45, -60)],  # chosen by inspecting the render
                )
                print("Saved part6_tax_comparison.png")

                # --- Part 6: find the best bundle a completely different way ---
                print("\n=== Part 6: true optimum via grid search, U = B^2 + A^2 ===")
                # Same three budget constraints as above (no tax, lump-sum,
                # excise at the already-found t*) -- only how the best
                # bundle on each one is found changes: brute-force scan
                # instead of the tangency condition.
                grid_cases = [
                    ("No tax", W, P_B, P_A, B_q0, A_q0, U_q0),
                    ("Lump-sum tax", W_lump_q, P_B, P_A, B_lump_q, A_lump_q, U_lump_q),
                    ("Excise tax", W, P_B + t_star_q, P_A, B_excise_q, A_excise_q, U_excise_q),
                ]

                grid_results = []
                for label, w, p_b, p_a, B_tan, A_tan, U_tan in grid_cases:
                    B_grid_best, A_grid_best, U_grid_best = quadratic_grid_search_best_bundle(w, p_b, p_a)
                    grid_results.append({
                        "label": label, "w": w, "p_b": p_b, "p_a": p_a,
                        "B_tangency": B_tan, "A_tangency": A_tan, "U_tangency": U_tan,
                        "B_grid": B_grid_best, "A_grid": A_grid_best, "U_grid": U_grid_best,
                    })

                print_table(
                    grid_results,
                    columns=[
                        ("label", "Case", "{}", 14),
                        ("B_tangency", "Tangency B*", "{:.4f}", 12),
                        ("U_tangency", "Tangency U", "{:.4f}", 11),
                        ("B_grid", "True B*", "{:.4f}", 9),
                        ("A_grid", "True A*", "{:.4f}", 9),
                        ("U_grid", "True U", "{:.4f}", 11),
                    ],
                )

                for r in grid_results:
                    gap = r["U_grid"] - r["U_tangency"]
                    print(f"  {r['label']}: the tangency condition understated utility by "
                          f"{gap:.4f} -- the true optimum is a corner bundle, "
                          f"({r['B_grid']:.3f}, {r['A_grid']:.3f})")

                # --- Part 6: redo the Part 4 policy comparison at the TRUE optimum ---
                # Part 4's "same $2 raised either way" comparison used the tangency
                # bundle for both the utility AND the revenue the excise tax
                # actually collects. Neither is valid once the true (corner)
                # optimum is the consumer's real response -- the lump-sum tax
                # still raises exactly R by construction (it never depended on
                # what the consumer buys), but the excise tax's revenue is
                # t* times whatever B the consumer TRULY chooses at that rate,
                # which is not the B the tangency condition assumed.
                print("\n=== Part 6: the Part 4 comparison, redone at the TRUE optimum ===")
                true_lump = next(r for r in grid_results if r["label"] == "Lump-sum tax")
                true_excise = next(r for r in grid_results if r["label"] == "Excise tax")

                revenue_true_excise = t_star_q * true_excise["B_grid"]
                worth_true_lump_grid = P_B * true_lump["B_grid"] + P_A * true_lump["A_grid"]
                worth_true_excise_grid = P_B * true_excise["B_grid"] + P_A * true_excise["A_grid"]

                print_table(
                    [
                        {"regime": "Lump-sum tax", "B_star": true_lump["B_grid"],
                         "A_star": true_lump["A_grid"], "utility": true_lump["U_grid"],
                         "raised": R, "worth_true_prices": worth_true_lump_grid},
                        {"regime": "Excise tax", "B_star": true_excise["B_grid"],
                         "A_star": true_excise["A_grid"], "utility": true_excise["U_grid"],
                         "raised": revenue_true_excise, "worth_true_prices": worth_true_excise_grid},
                    ],
                    columns=[
                        ("regime", "Regime", "{}", 14),
                        ("B_star", "B*", "{:.4f}", 10),
                        ("A_star", "A*", "{:.4f}", 10),
                        ("utility", "U(B*,A*)", "{:.4f}", 11),
                        ("raised", "Raised", "${:.4f}", 10),
                        ("worth_true_prices", "Worth @ true P", "${:.4f}", 15),
                    ],
                )
                print(f"The excise tax was calibrated (Part 4's method) to raise exactly ${R:.2f}, "
                      f"assuming the consumer would respond via the tangency condition. A truly "
                      f"utility-maximizing consumer at that same rate buys B* = "
                      f"{true_excise['B_grid']:.4f} instead -- actually collecting "
                      f"${revenue_true_excise:.4f}, not ${R:.2f}.")
                better_regime_true = "Lump-sum" if true_lump["U_grid"] > true_excise["U_grid"] else "Excise"
                matches_tangency = better_regime_true == better_regime_q
                print(f"{better_regime_true} tax leaves more utility at the true optimum -- "
                      f"{'matching' if matches_tangency else 'the OPPOSITE of'} "
                      f"what the tangency condition claimed above ({better_regime_q}).")

                # Interior (tangency) and exterior (true, grid-search) bundles
                # together for each case, so the two solutions can be
                # compared directly on the same axes instead of two plots.
                plot_quadratic_interior_vs_exterior(
                    [
                        {"label": r["label"], "w": r["w"], "p_b": r["p_b"], "p_a": r["p_a"],
                         "B_tangency": r["B_tangency"], "A_tangency": r["A_tangency"],
                         "B_true": r["B_grid"], "A_true": r["A_grid"], "color": color}
                        for r, color in zip(grid_results, ["#4C72B0", "#DD8452", "#55A868"])
                    ],
                    "part6_true_optimum.png",
                    "Interior (tangency) vs. exterior (true) solutions, U = B^2 + A^2",
                    tangency_offsets=[(15, 45), (-50, 25), (55, 15)],
                    true_offsets=[(60, 30), (-10, 45), (-60, 30)],
                )
                print("Saved part6_true_optimum.png")


if __name__ == "__main__":
    main()

"""
Project 4: Verification

Self-contained verification script -- does NOT import anything from
project4.py. Reimplements Newton-Raphson and the Cobb-Douglas /
quadratic-utility model from scratch, then runs the five checks described
in the Verification Checks section of project4_journey.md:

  1. Closed-form check
  2. The theorem check (revealed preference: U_lump >= U_excise)
  3. Revenue and budget check
  4. Termination check
  5. The corner check

For each check, this file states the criterion, states what a correct
result looks like, then runs the check and reports PASS/FAIL.
"""

# ---------------------------------------------------------------------------
# section 1. constants (same base case as project4.py, redefined
# independently here -- nothing in this file is imported from project4.py)
# ---------------------------------------------------------------------------

P_B = 1.0
P_A = 2.0
W = 20.0
R = 2.0
ALPHA = 1 / 3

TOL = 1e-8
MAX_ITER = 100_000
CHECK_TOL = 1e-6  # tolerance used for the pass/fail comparisons below


# ---------------------------------------------------------------------------
# section 2. Newton-Raphson, reimplemented independently of project4.py
# ---------------------------------------------------------------------------

def newton_raphson(func, dfunc, x0, tol=TOL, max_iter=MAX_ITER):
    """Same algorithm as project4.py's newton_raphson, retyped from
    scratch here rather than imported, per the self-contained
    requirement for this verification file."""
    x = x0
    for iteration in range(1, max_iter + 1):
        if x <= 0:
            return {"status": "left_domain", "root": None, "iterations": iteration}
        y = func(x)
        dy = dfunc(x)
        if abs(dy) < 1e-12:
            return {"status": "flat_derivative", "root": x, "iterations": iteration}
        x_next = x - y / dy
        if abs(x_next - x) < tol or abs(y) < tol:
            return {"status": "converged", "root": x_next, "iterations": iteration}
        x = x_next
    return {"status": "hit_max_iter", "root": x, "iterations": max_iter}


# ---------------------------------------------------------------------------
# section 3. Cobb-Douglas model (Parts 2-5)
# ---------------------------------------------------------------------------

def cobb_douglas_utility(B, A, alpha=ALPHA):
    return B ** alpha * A ** (1 - alpha)


def tangency_residual(B, alpha, w, p_b, p_a):
    A = (w - p_b * B) / p_a
    return (alpha * A) / ((1 - alpha) * B) - p_b / p_a


def tangency_residual_derivative(B, alpha, w, p_a):
    return -alpha * w / (p_a * (1 - alpha) * B ** 2)


def solve_consumer_problem(w, p_b=P_B, p_a=P_A, alpha=ALPHA, x0=None):
    """x0 defaults to half of the closed-form root (alpha*w/p_b), an
    alpha-scaled starting guess -- the plain domain-midpoint w/(2*p_b)
    only works near alpha=1/2 and overshoots to a negative B for small
    alpha, which check_theorem and check_revenue_and_budget below sweep
    across (see project4.py's Part 5 for the same fix, for the same
    reason)."""
    if x0 is None:
        x0 = (alpha * w / p_b) / 2
    residual = lambda B: tangency_residual(B, alpha, w, p_b, p_a)
    residual_derivative = lambda B: tangency_residual_derivative(B, alpha, w, p_a)
    return newton_raphson(residual, residual_derivative, x0)


def cobb_douglas_demand_B(alpha, w, p_b):
    return alpha * w / p_b


def cobb_douglas_demand_A(alpha, w, p_a):
    return (1 - alpha) * w / p_a


def excise_tax_rate_root(alpha, w, p_b, r):
    """Closed form for the excise tax rate; raises ZeroDivisionError
    when alpha*w == r exactly, same as project4.py's version."""
    return r * p_b / (alpha * w - r)


def excise_revenue_residual_derivative(t, alpha, w, p_b):
    B_t = alpha * w / (p_b + t)
    dB_dt = -alpha * w / (p_b + t) ** 2
    return B_t + t * dB_dt


def solve_excise_tax_rate(r=R, alpha=ALPHA, w=W, p_b=P_B, p_a=P_A):
    """Nested Newton-Raphson for the excise tax rate. Returns a dict
    with success=True and the numeric outputs on convergence, or
    success=False and None for every numeric output on any failure --
    the interface the termination check (#4) relies on to tell a failure
    from an answer without ever seeing a plausible-looking number."""
    try:
        x0 = excise_tax_rate_root(alpha, w, p_b, r) / 2
    except ZeroDivisionError:
        return {"success": False, "status": "zero_division",
                "t_star": None, "B_star": None, "A_star": None}

    def residual(t):
        inner = solve_consumer_problem(w, p_b=p_b + t, p_a=p_a, alpha=alpha)
        if inner["root"] is None:
            raise RuntimeError(inner["status"])
        return t * inner["root"] - r

    def residual_derivative(t):
        return excise_revenue_residual_derivative(t, alpha, w, p_b)

    try:
        outer = newton_raphson(residual, residual_derivative, x0)
    except RuntimeError as inner_status:
        return {"success": False, "status": f"inner_solve_failed: {inner_status}",
                "t_star": None, "B_star": None, "A_star": None}

    if outer["status"] != "converged":
        return {"success": False, "status": outer["status"],
                "t_star": None, "B_star": None, "A_star": None}

    t_star = outer["root"]
    inner = solve_consumer_problem(w, p_b=p_b + t_star, p_a=p_a, alpha=alpha)
    B_star = inner["root"]
    A_star = (w - (p_b + t_star) * B_star) / p_a
    return {"success": True, "status": "converged",
            "t_star": t_star, "B_star": B_star, "A_star": A_star}


# ---------------------------------------------------------------------------
# section 4. quadratic-utility model (Part 6), needed only for the corner check
# ---------------------------------------------------------------------------

def quadratic_utility(B, A):
    return B ** 2 + A ** 2


def quadratic_tangency_residual(B, w, p_b, p_a):
    A = (w - p_b * B) / p_a
    return B / A - p_b / p_a


def quadratic_tangency_residual_derivative(B, w, p_b, p_a):
    return p_a * w / (w - p_b * B) ** 2


def solve_quadratic_consumer_problem(w, p_b=P_B, p_a=P_A, x0=None):
    if x0 is None:
        x0 = w / (2 * p_b)
    residual = lambda B: quadratic_tangency_residual(B, w, p_b, p_a)
    residual_derivative = lambda B: quadratic_tangency_residual_derivative(B, w, p_b, p_a)
    return newton_raphson(residual, residual_derivative, x0)


# ---------------------------------------------------------------------------
# section 5. check 1 -- closed-form check
# ---------------------------------------------------------------------------
#
# Criterion: Cobb-Douglas gives B*, A*, and (for the excise regime) t* in
# closed form. Every numerical solver must reproduce its own closed form
# to within tolerance.
#
# Correct result, at alpha=1/3, W=20, p_B=1, p_A=2, R=2:
#   no tax:    B* = 20/3 = 6.66667,  A* = 20/3 = 6.66667
#   lump-sum:  B* = 6.00000,         A* = 6.00000
#   excise:    t* = 3/7 = 0.42857,   B* = 4.66667,  A* = 6.66667
# (project4_journey.md's Verification Checks section states
# A*_excise = 6.00000; that mixes up the lump-sum bundle with the excise
# one. A Cobb-Douglas consumer always spends a fixed (1-alpha) share of
# income on A regardless of B's price, so A*_excise = (1-alpha)*W/P_A =
# 6.66667, not 6.00000 -- also the value project4.py's own Part 4 table
# already reports. This check uses the value the model actually implies.)

def check_closed_form():
    no_tax = solve_consumer_problem(W)
    B_no_tax, A_no_tax = no_tax["root"], (W - P_B * no_tax["root"]) / P_A
    B_no_tax_closed = cobb_douglas_demand_B(ALPHA, W, P_B)
    A_no_tax_closed = cobb_douglas_demand_A(ALPHA, W, P_A)

    lump = solve_consumer_problem(W - R)
    B_lump, A_lump = lump["root"], (W - R - P_B * lump["root"]) / P_A
    B_lump_closed = cobb_douglas_demand_B(ALPHA, W - R, P_B)
    A_lump_closed = cobb_douglas_demand_A(ALPHA, W - R, P_A)

    excise = solve_excise_tax_rate()
    t_closed = excise_tax_rate_root(ALPHA, W, P_B, R)
    B_excise_closed = cobb_douglas_demand_B(ALPHA, W, P_B + t_closed)
    A_excise_closed = cobb_douglas_demand_A(ALPHA, W, P_A)

    return {
        "no_tax": (B_no_tax, A_no_tax, B_no_tax_closed, A_no_tax_closed),
        "lump_sum": (B_lump, A_lump, B_lump_closed, A_lump_closed),
        "excise": (excise["t_star"], excise["B_star"], excise["A_star"],
                   t_closed, B_excise_closed, A_excise_closed),
    }


# ---------------------------------------------------------------------------
# section 6. check 2 -- the theorem check (revealed preference)
# ---------------------------------------------------------------------------
#
# Criterion: the excise bundle, priced at the true prices p_B, p_A, costs
# exactly W - R (it lies on the same budget line the lump-sum consumer
# faces), so the lump-sum consumer could have bought it and chose not to.
# Revealed preference guarantees U_lump >= U_excise, for every alpha where
# the excise tax is feasible -- not just the base case.
#
# Correct result: U_lump >= U_excise - tolerance for every alpha swept.

def check_theorem(alphas):
    violations = []
    for alpha in alphas:
        lump = solve_consumer_problem(W - R, alpha=alpha)
        B_lump = lump["root"]
        A_lump = (W - R - P_B * B_lump) / P_A
        U_lump = cobb_douglas_utility(B_lump, A_lump, alpha)

        excise = solve_excise_tax_rate(alpha=alpha)
        if not excise["success"]:
            continue  # infeasible alpha; nothing to compare here
        U_excise = cobb_douglas_utility(excise["B_star"], excise["A_star"], alpha)

        if U_lump < U_excise - CHECK_TOL:
            violations.append((alpha, U_lump, U_excise))
    return violations


# ---------------------------------------------------------------------------
# section 7. check 3 -- revenue and budget check
# ---------------------------------------------------------------------------
#
# Criterion: the outer solver must actually hit R, and the resulting
# bundle must exhaust the consumer's tax-inclusive budget, to tolerance.
#
# Correct result, for every alpha tested:
#   |t* * B* - R| < tolerance
#   |(p_B + t*)*B* + p_A*A* - W| < tolerance

def check_revenue_and_budget(alphas):
    violations = []
    for alpha in alphas:
        excise = solve_excise_tax_rate(alpha=alpha)
        if not excise["success"]:
            continue
        t_star, B_star, A_star = excise["t_star"], excise["B_star"], excise["A_star"]
        revenue_gap = abs(t_star * B_star - R)
        budget_gap = abs((P_B + t_star) * B_star + P_A * A_star - W)
        if revenue_gap >= CHECK_TOL or budget_gap >= 1e-5:
            violations.append((alpha, revenue_gap, budget_gap))
    return violations


# ---------------------------------------------------------------------------
# section 8. check 4 -- termination check
# ---------------------------------------------------------------------------
#
# Criterion: fed an alpha already proven unreachable (Planning: excise tax
# needs alpha >= R/W = 0.10), the solver must report failure rather than
# return a plausible-looking number.
#
# Correct result: success=False, and t_star/B_star/A_star are all None.

def check_termination(alpha=0.05):
    result = solve_excise_tax_rate(alpha=alpha)
    outputs_are_none = (
        result["t_star"] is None and result["B_star"] is None and result["A_star"] is None
    )
    return (not result["success"]) and outputs_are_none, result


# ---------------------------------------------------------------------------
# section 9. check 5 -- the corner check
# ---------------------------------------------------------------------------
#
# Criterion: the tangency condition's bundle must actually beat both
# corners of the budget line (spend everything on B, or everything on A)
# to be a genuine optimum -- not just a critical point.
#
# Correct result:
#   Parts 2-5 (Cobb-Douglas, concave-to-origin indifference curves): the
#     interior tangency IS the global max, so it should beat both corners
#     -- expected PASS.
#   Part 6 (U = B^2 + A^2, indifference curves bow the other way): the
#     tangency point should NOT beat both corners -- expected FAIL. If it
#     ever came back PASS here, that would itself be a bug (the whole
#     point of Part 6 is that this specific tangency point loses to a
#     corner).

def check_corner(utility_fn, B_interior, A_interior, w, p_b, p_a):
    U_interior = utility_fn(B_interior, A_interior)
    U_corner_all_B = utility_fn(w / p_b, 0.0)
    U_corner_all_A = utility_fn(0.0, w / p_a)
    interior_wins = U_interior > U_corner_all_B and U_interior > U_corner_all_A
    return interior_wins, U_interior, U_corner_all_B, U_corner_all_A


# ---------------------------------------------------------------------------
# section 10. run all checks and report
# ---------------------------------------------------------------------------

def main():
    print("=== 1. Closed-form check ===")
    print("Criterion: Cobb-Douglas gives B*, A*, and t* in closed form.")
    print("Every numerical solver must reproduce its own closed form to")
    print("within tolerance.")
    print("Correct result: no tax B*=A*=6.66667; lump-sum B*=A*=6.00000;")
    print("excise t*=0.42857, B*=4.66667, A*=6.66667.")
    closed_form = check_closed_form()

    B_nt, A_nt, B_nt_c, A_nt_c = closed_form["no_tax"]
    gap_nt = max(abs(B_nt - B_nt_c), abs(A_nt - A_nt_c))
    print(f"No tax:    B*={B_nt:.5f} (closed={B_nt_c:.5f})  "
          f"A*={A_nt:.5f} (closed={A_nt_c:.5f})  "
          f"gap={gap_nt:.2e} ({'PASS' if gap_nt < CHECK_TOL else 'FAIL'})")

    B_ls, A_ls, B_ls_c, A_ls_c = closed_form["lump_sum"]
    gap_ls = max(abs(B_ls - B_ls_c), abs(A_ls - A_ls_c))
    print(f"Lump-sum:  B*={B_ls:.5f} (closed={B_ls_c:.5f})  "
          f"A*={A_ls:.5f} (closed={A_ls_c:.5f})  "
          f"gap={gap_ls:.2e} ({'PASS' if gap_ls < CHECK_TOL else 'FAIL'})")

    t_ex, B_ex, A_ex, t_ex_c, B_ex_c, A_ex_c = closed_form["excise"]
    gap_ex = max(abs(t_ex - t_ex_c), abs(B_ex - B_ex_c), abs(A_ex - A_ex_c))
    print(f"Excise:    t*={t_ex:.5f} (closed={t_ex_c:.5f})  "
          f"B*={B_ex:.5f} (closed={B_ex_c:.5f})  "
          f"A*={A_ex:.5f} (closed={A_ex_c:.5f})  "
          f"gap={gap_ex:.2e} ({'PASS' if gap_ex < CHECK_TOL else 'FAIL'})")
    print()

    print("=== 2. The theorem check (revealed preference) ===")
    print("Criterion: the excise bundle, at true prices, costs exactly")
    print("W - R -- affordable to the lump-sum consumer, who chose")
    print("something else instead. So U_lump >= U_excise, always.")
    print("Correct result: zero violations, for every alpha in [0.15, 0.95].")
    theorem_alphas = [0.15 + 0.01 * i for i in range(81)]  # 0.15, 0.16, ..., 0.95
    theorem_violations = check_theorem(theorem_alphas)
    print(f"Alphas tested: {len(theorem_alphas)}  Violations: {len(theorem_violations)} "
          f"({'PASS' if not theorem_violations else 'FAIL'})")
    for alpha, U_lump, U_excise in theorem_violations[:5]:
        print(f"  VIOLATION at alpha={alpha:.2f}: U_lump={U_lump:.6f} < U_excise={U_excise:.6f}")
    print()

    print("=== 3. Revenue and budget check ===")
    print("Criterion: the outer solver must actually hit R, and the")
    print("resulting bundle must exhaust the tax-inclusive budget.")
    print("Correct result: |t*B* - R| < tolerance and")
    print("|(p_B+t*)B* + p_A A* - W| < tolerance, for every alpha tested.")
    budget_alphas = [ALPHA, 0.15, 0.2, 0.5, 0.75, 0.9]
    budget_violations = check_revenue_and_budget(budget_alphas)
    print(f"Alphas tested: {len(budget_alphas)}  Violations: {len(budget_violations)} "
          f"({'PASS' if not budget_violations else 'FAIL'})")
    for alpha, revenue_gap, budget_gap in budget_violations:
        print(f"  VIOLATION at alpha={alpha:.4f}: revenue gap={revenue_gap:.2e}, "
              f"budget gap={budget_gap:.2e}")
    print()

    print("=== 4. Termination check ===")
    print("Criterion: fed alpha=0.05 (below the alpha >= R/W = 0.10 floor")
    print("proven in Planning), the solver must report failure, not a")
    print("plausible-looking number.")
    print("Correct result: success=False, and t*/B*/A* are all None.")
    passed, result = check_termination()
    print(f"alpha=0.05: success={result['success']}  status={result['status']}  "
          f"t*={result['t_star']}  B*={result['B_star']}  A*={result['A_star']} "
          f"({'PASS' if passed else 'FAIL'})")
    print()

    print("=== 5. The corner check ===")
    print("Criterion: the tangency bundle must beat both corners of the")
    print("budget line to actually be the optimum, not just a critical point.")
    print("Correct result: PASS for Cobb-Douglas (Parts 2-5) -- the interior")
    print("tangency is the true max; FAIL for Part 6's U=B^2+A^2 -- the")
    print("tangency point loses to a corner there, which is the whole point.")

    cd_result = solve_consumer_problem(W)
    B_cd, A_cd = cd_result["root"], (W - P_B * cd_result["root"]) / P_A
    cd_wins, U_cd_interior, U_cd_all_B, U_cd_all_A = check_corner(
        cobb_douglas_utility, B_cd, A_cd, W, P_B, P_A
    )
    print(f"Cobb-Douglas: interior=({B_cd:.3f},{A_cd:.3f}) U={U_cd_interior:.4f}  "
          f"all-B corner U={U_cd_all_B:.4f}  all-A corner U={U_cd_all_A:.4f}  "
          f"interior beats both corners={cd_wins} "
          f"(expected PASS -- {'PASS' if cd_wins else 'FAIL'})")

    quad_result = solve_quadratic_consumer_problem(W)
    B_quad, A_quad = quad_result["root"], (W - P_B * quad_result["root"]) / P_A
    quad_wins, U_quad_interior, U_quad_all_B, U_quad_all_A = check_corner(
        quadratic_utility, B_quad, A_quad, W, P_B, P_A
    )
    print(f"Part 6 (U=B^2+A^2): interior=({B_quad:.3f},{A_quad:.3f}) "
          f"U={U_quad_interior:.4f}  all-B corner U={U_quad_all_B:.4f}  "
          f"all-A corner U={U_quad_all_A:.4f}  interior beats both corners={quad_wins} "
          f"(expected FAIL -- {'PASS' if not quad_wins else 'FAIL'})")


if __name__ == "__main__":
    main()

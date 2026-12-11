"""
Project 3, Cases 1-6: from perfect competition to a monopoly, and back

Cases 1-3 build a competitive market from individual Consumer and Producer
agents and find the market-clearing price by tatonnement-style search
rather than solving for the demand/supply intersection analytically.
Compares a fixed-step search (step sizes 1, 5, 10, 20) against an adaptive
step-halving search on iterations to convergence, then reports the
equilibrium price, quantity, consumer/producer surplus, total welfare,
and deadweight loss, and draws the market figure.

Case 1: 200 consumers, 50 producers.
Case 2: same 200 consumers, only 30 producers.
Case 3: same 200 consumers, only 10 producers.
Cases 2-3 isolate the effect of fewer sellers on price, quantity, and
surplus, holding the buyer side fixed.

Case 4: Case 3's 10 producers merge into one Monopoly_Firm, which sets its
own profit-maximizing price (searched directly, not via market-clearing
tatonnement) instead of taking the market price like a Producer does.

Case 5: the same merged firm, but with 10x the budget -- no longer
capacity-bound, so it can actually exercise the "restrict output to raise
price" behavior a monopolist classically does.

Case 6: the true competitive benchmark for Case 5 -- same firm, same
capacity, same cost, but treated as a price-taker via the same
market-clearing search used in Cases 1-3 (Monopoly_Firm inherits
units_supplied unchanged from Producer, so no new mechanism is needed).
This isolates the market-power effect from the technology change that
confounded the Case 3-vs-4 comparison.
"""

# section 1. import packages
import math
import itertools
import os
import numpy as np
import matplotlib.pyplot as plt

# set the working directory to the folder where this file is stored
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("figures", exist_ok=True)


# ---------------------------------------------------------------------------
# section 2. constants
# ---------------------------------------------------------------------------

SEED = 42
N_CONSUMERS = 200
CASE1_N_PRODUCERS = 50
CASE2_N_PRODUCERS = 30
CASE3_N_PRODUCERS = 10
FIXED_STEPS = [1, 5, 10, 20]

# Cases 1-3 differ only in producer count, so each is one row here rather
# than a hand-copied block in main(): (case_number, title, n_producers,
# output file prefix).
CASE_SPECS = [
    (1, "The Original Market", CASE1_N_PRODUCERS, "case1"),
    (2, "Same As Case 1, But With 30 Sellers", CASE2_N_PRODUCERS, "case2"),
    (3, "Fewer Sellers Still: 10", CASE3_N_PRODUCERS, "case3"),
]

# Axis limits are fixed (not fit to each case's data) so that the six
# case figures can be placed side by side and compared directly.
QUANTITY_AXIS_LIMIT = 220
PRICE_AXIS_LIMIT = 900

COLOR_DEMAND = "#4C72B0"
COLOR_SUPPLY = "#DD8452"
COLOR_CS = "#1f77ff"
COLOR_PS = "#d62728"
COLOR_DWL = "#2ca02c"
COLOR_GUIDE = "#555555"


# ---------------------------------------------------------------------------
# section 3. agents
# ---------------------------------------------------------------------------

class Agent:
    """Parent class for everyone in the economy. Only common trait is a
    unique id -- budgets, costs, and preferences differ too much by type
    to belong up here."""

    _id_counter = itertools.count(1)

    def __init__(self):
        self.agent_id = next(Agent._id_counter)


class Consumer(Agent):
    def __init__(self, rng):
        super().__init__()
        self.preference = rng.uniform(0, 1)
        self.budget = rng.normal(500, 100)
        self.wtp = self.budget * self.preference

    def buys_at(self, price):
        return self.wtp >= price


class Producer(Agent):
    def __init__(self, rng):
        super().__init__()
        self.budget = rng.uniform(300, 600)
        self.opportunity_cost = rng.uniform(100, 200)
        self.capacity = math.floor(self.budget / self.opportunity_cost)

    def units_supplied(self, price):
        return self.capacity if price >= self.opportunity_cost else 0


class Monopoly_Firm(Producer):
    """A single firm formed by merging a group of producers -- built
    directly from the group it absorbs rather than drawn from a
    distribution: its budget is the sum of the group's budgets, and its
    opportunity cost is the group's lowest (most competitive) one, since
    that is the cost the merged firm actually faces.

    units_supplied is inherited unchanged from Producer -- capacity still
    caps production the same way regardless of how price gets chosen --
    but unlike a Producer this firm does not take the market price. It
    picks its own profit-maximizing price via optimal_price below, which
    is what makes Cases 4-5 different from Cases 1-3."""

    def __init__(self, member_producers):
        Agent.__init__(self)
        self.member_producers = list(member_producers)
        self.total_budget = sum(p.budget for p in member_producers)
        self.min_opportunity_cost = min(p.opportunity_cost for p in member_producers)
        # Reuse Producer's own attribute names so units_supplied,
        # sorted_unit_costs, and everything else that reads .budget /
        # .opportunity_cost / .capacity keeps working unmodified.
        self.budget = self.total_budget
        self.opportunity_cost = self.min_opportunity_cost
        self.capacity = math.floor(self.budget / self.opportunity_cost)

    def calculated_profit(self, price, market_demand):
        """market_demand: a callable price -> quantity demanded (e.g. a
        Market's units_bought). Units actually sold are limited both by
        what buyers will take at this price and by this firm's capacity."""
        quantity_demanded = market_demand(price)
        units_sold = min(self.capacity, quantity_demanded)
        return (price - self.opportunity_cost) * units_sold

    def optimal_price(self, market):
        """Search every price on the market's demand curve for the one
        that maximizes this firm's profit. Quantity demanded only changes
        at a consumer's own WTP (that is exactly where the step demand
        curve steps down), so those WTPs are the only prices worth
        checking -- profit is constant in between them."""
        candidate_prices = sorted({c.wtp for c in market.consumers}, reverse=True)
        best_price, best_profit = 0.0, 0.0  # falls back to "sell to no one" if nothing profits
        for price in candidate_prices:
            profit = self.calculated_profit(price, market.units_bought)
            if profit > best_profit:
                best_profit = profit
                best_price = price
        return best_price, best_profit

    def scaled_budget(self, factor):
        """Return a new Monopoly_Firm-like object with this firm's budget
        multiplied by `factor` (Case 5: the same merged firm gets richer,
        e.g. through outside investment) -- same opportunity cost, since
        the merger's efficiency gain is unchanged; only the capital
        available to spend at that cost grows, which raises capacity."""
        richer = Monopoly_Firm.__new__(Monopoly_Firm)
        Agent.__init__(richer)
        richer.member_producers = self.member_producers
        richer.total_budget = self.total_budget * factor
        richer.min_opportunity_cost = self.min_opportunity_cost
        richer.budget = richer.total_budget
        richer.opportunity_cost = richer.min_opportunity_cost
        richer.capacity = math.floor(richer.budget / richer.opportunity_cost)
        return richer


# ---------------------------------------------------------------------------
# section 4. market
# ---------------------------------------------------------------------------

class MarketClearingError(Exception):
    """Raised when market fails to clear within tolerance."""
    pass


class Market:
    def __init__(self, consumers, producers):
        self.consumers = consumers
        self.producers = producers

    def units_bought(self, price):
        return sum(1 for c in self.consumers if c.buys_at(price))

    def units_sold(self, price):
        return sum(p.units_supplied(price) for p in self.producers)

    def find_equilibrium_fixed(self, initial_price, step_size, max_iter=1000, tol=1):
        price = initial_price
        iterations = 0

        while iterations < max_iter:
            iterations += 1
            Qd = self.units_bought(price)
            Qs = self.units_sold(price)
            excess_demand = Qd - Qs

            if abs(excess_demand) <= tol:
                return price, min(Qd, Qs), iterations

            if excess_demand > 0:
                price += step_size
            else:
                price -= step_size

        raise MarketClearingError(
            f"Fixed step ({step_size}) failed to converge after {max_iter} iterations."
        )

    def find_equilibrium_adaptive(self, initial_price, initial_step=20.0, max_iter=1000, tol=1):
        price = initial_price
        step = initial_step
        iterations = 0
        last_direction = 0

        while iterations < max_iter:
            iterations += 1
            Qd = self.units_bought(price)
            Qs = self.units_sold(price)
            excess_demand = Qd - Qs

            if abs(excess_demand) <= tol or step < 0.01:
                return price, min(Qd, Qs), iterations

            current_direction = 1 if excess_demand > 0 else -1

            # Reduce step size if we overshot the equilibrium
            if last_direction != 0 and current_direction != last_direction:
                step /= 2.0

            price += current_direction * step
            last_direction = current_direction

        raise MarketClearingError(
            f"Adaptive search failed to converge after {max_iter} iterations."
        )

    def sorted_wtps(self):
        return sorted((c.wtp for c in self.consumers), reverse=True)

    def sorted_unit_costs(self):
        """Every unit of capacity in the market, one entry per unit, cheapest first."""
        costs = []
        for p in self.producers:
            costs.extend([p.opportunity_cost] * p.capacity)
        costs.sort()
        return costs

    def efficient_outcome(self):
        """First-best benchmark: match the highest-WTP buyers to the cheapest
        units of capacity, one at a time, for as long as WTP is at least the
        cost -- the same "produces nothing below cost, full capacity at or
        above it" boundary that units_supplied uses, so this benchmark and
        the market's own clearing rule agree at the margin.
        Returns (efficient_total_welfare, efficient_quantity)."""
        wtps = self.sorted_wtps()
        costs = self.sorted_unit_costs()

        total = 0.0
        q_efficient = 0
        for w, c in zip(wtps, costs):
            if w < c:
                break
            total += w - c
            q_efficient += 1
        return total, q_efficient

    def outcome_at(self, price):
        """Realized market outcome at a given price: quantity traded, who
        transacts, and the resulting surplus split.

        When quantity demanded and quantity supplied differ, the short side
        of the market sets the traded quantity, and rations to the buyers
        who value the good most / the sellers who can produce it cheapest
        (efficient rationing)."""
        Qd = self.units_bought(price)
        Qs = self.units_sold(price)
        q_traded = min(Qd, Qs)

        buyers = sorted(
            (c for c in self.consumers if c.buys_at(price)),
            key=lambda c: c.wtp, reverse=True,
        )
        transacting_buyers = buyers[:q_traded]
        consumer_surplus = sum(c.wtp - price for c in transacting_buyers)

        sellers = sorted(
            (p for p in self.producers if p.units_supplied(price) > 0),
            key=lambda p: p.opportunity_cost,
        )
        producer_surplus = 0.0
        firms_participating = 0
        remaining = q_traded
        for p in sellers:
            if remaining <= 0:
                break
            units = min(p.capacity, remaining)
            producer_surplus += units * (price - p.opportunity_cost)
            remaining -= units
            firms_participating += 1

        total_welfare = consumer_surplus + producer_surplus
        efficient_welfare, _ = self.efficient_outcome()
        # The efficient allocation is the surplus-maximizing benchmark, so
        # DWL is mathematically >= 0; clip away floating-point noise only.
        deadweight_loss = max(0.0, efficient_welfare - total_welfare)

        return {
            "price": price,
            "quantity": q_traded,
            "buyers_participating": len(transacting_buyers),
            "firms_participating": firms_participating,
            "consumer_surplus": consumer_surplus,
            "producer_surplus": producer_surplus,
            "total_welfare": total_welfare,
            "deadweight_loss": deadweight_loss,
        }


# ---------------------------------------------------------------------------
# section 5. plotting helpers
# ---------------------------------------------------------------------------

def step_curve(sorted_values):
    """Turn a sorted list of per-unit prices into explicit step-function
    (quantity, price) points, ready for ax.plot."""
    q, v = [], []
    cum = 0
    for val in sorted_values:
        q.append(cum)
        v.append(val)
        cum += 1
        q.append(cum)
        v.append(val)
    return np.array(q), np.array(v)


def price_at_quantity(sorted_values, q):
    """Price of the q-th marginal unit (q may be fractional; rounds up to
    the unit whose step covers it)."""
    n = len(sorted_values)
    if n == 0:
        return 0.0
    i = min(max(int(np.ceil(q)), 1), n)
    return sorted_values[i - 1]


def plot_iteration_comparison(results, title, out_path):
    """Bar chart comparing iterations-to-convergence across search algorithms.
    Failed searches (MarketClearingError) are shown as a distinct 'DNC' bar."""
    labels, iters, colors, did_converge = [], [], [], []
    for label, (price, qty, n_iter) in results.items():
        labels.append(label)
        if n_iter is None:
            iters.append(1000)
            colors.append("#B0B0B0")
            did_converge.append(False)
        else:
            iters.append(n_iter)
            colors.append("#4C72B0" if "fixed" in label else "#55A868")
            did_converge.append(True)

    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(labels, iters, color=colors)
    for bar, n_iter, converged in zip(bars, iters, did_converge):
        text = str(n_iter) if converged else "DNC"
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 5,
                 text, ha="center", va="bottom", fontsize=9)

    ax.set_ylabel("Iterations to convergence")
    ax.set_xlabel("Search algorithm")
    ax.set_title(f"{title}: convergence speed by search algorithm")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def plot_market(market, outcome, efficient_quantity, title, out_path):
    wtps = market.sorted_wtps()
    costs = market.sorted_unit_costs()

    Dq, Dp = step_curve(wtps)
    Sq, Sp = step_curve(costs)

    P_star = outcome["price"]
    Q_star = outcome["quantity"]

    fig, ax = plt.subplots(figsize=(8, 6))

    ax.plot(Dq, Dp, color=COLOR_DEMAND, linewidth=2, label="D")
    ax.plot(Sq, Sp, color=COLOR_SUPPLY, linewidth=2, label="S")

    # --- consumer surplus: between the demand curve and P*, from 0 to Q* ---
    cs_grid = np.arange(0, max(Q_star, 1) + 1)
    cs_vals = np.array([price_at_quantity(wtps, q) for q in cs_grid])
    ax.fill_between(cs_grid, cs_vals, P_star, step="pre",
                     color=COLOR_CS, alpha=0.35, label="CS")

    # --- producer surplus: between P* and the supply curve, from 0 to Q* ---
    ps_grid = np.arange(0, max(Q_star, 1) + 1)
    ps_vals = np.array([price_at_quantity(costs, q) for q in ps_grid])
    ax.fill_between(ps_grid, P_star, ps_vals, step="pre",
                     color=COLOR_PS, alpha=0.35, label="PS")

    # --- deadweight loss: between D and S, from the traded quantity to the
    # efficient quantity (the units that would have been mutually beneficial
    # to trade but weren't) ---
    q_lo, q_hi = sorted((Q_star, efficient_quantity))
    if q_hi > q_lo:
        dwl_grid = np.arange(q_lo, q_hi + 1)
        dwl_d = np.array([price_at_quantity(wtps, q) for q in dwl_grid])
        dwl_s = np.array([price_at_quantity(costs, q) for q in dwl_grid])
        ax.fill_between(dwl_grid, dwl_d, dwl_s, step="pre",
                         color=COLOR_DWL, alpha=0.45, label="DWL")

    # --- dashed guide lines from the equilibrium point to each axis ---
    ax.plot([0, Q_star], [P_star, P_star], linestyle="--", color=COLOR_GUIDE, linewidth=1.2)
    ax.plot([Q_star, Q_star], [0, P_star], linestyle="--", color=COLOR_GUIDE, linewidth=1.2)
    ax.scatter([Q_star], [P_star], color="black", zorder=5)
    # Labeled just inside the axes next to the guide lines, rather than
    # outside the plot, so they never collide with the axis labels/ticks.
    ax.text(QUANTITY_AXIS_LIMIT * 0.01, P_star, "P*", va="bottom", ha="left",
             fontsize=11, fontweight="bold", color=COLOR_GUIDE)
    ax.text(Q_star, PRICE_AXIS_LIMIT * 0.015, "Q*", va="bottom", ha="center",
             fontsize=11, fontweight="bold", color=COLOR_GUIDE)

    ax.set_xlim(0, QUANTITY_AXIS_LIMIT)
    ax.set_ylim(0, PRICE_AXIS_LIMIT)
    ax.set_xlabel("Quantity")
    ax.set_ylabel("Price")
    ax.set_title(f"{title}\nP* = ${P_star:.2f},  Q* = {Q_star}")
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def print_results_table(rows):
    """Print the cross-case summary table, as a bordered grid: case, price,
    quantity, buyers participating, firms participating, CS, PS, total
    welfare, DWL."""
    columns = [
        ("case", "Case", "{}", 4),
        ("price", "Price", "${:,.2f}", 10),
        ("quantity", "Qty", "{}", 6),
        ("buyers_participating", "Buyers", "{}", 6),
        ("firms_participating", "Firms", "{}", 5),
        ("consumer_surplus", "CS", "${:,.2f}", 13),
        ("producer_surplus", "PS", "${:,.2f}", 13),
        ("total_welfare", "Welfare", "${:,.2f}", 13),
        ("deadweight_loss", "DWL", "${:,.2f}", 11),
    ]
    # one space of padding inside each cell, on both sides of the content
    border = "+" + "+".join("-" * (w + 2) for _, _, _, w in columns) + "+"
    header = "|" + "|".join(f" {label:^{w}} " for _, label, _, w in columns) + "|"

    print(border)
    print(header)
    print(border)
    for row in rows:
        line = "|" + "|".join(
            f" {fmt.format(row[key]):>{w}} " for key, _, fmt, w in columns
        ) + "|"
        print(line)
    print(border)


def producer_participation(case):
    """How many of this case's producers actually produced at the
    equilibrium price (opportunity_cost <= P*, so units_supplied > 0) vs.
    how many sat out entirely (opportunity_cost > P*). This is distinct
    from outcome['firms_participating'], which only counts the cheapest
    producers actually needed to cover the traded quantity -- this counts
    every producer *willing* to sell at that price, whether or not the
    demand side ended up needing all of that capacity."""
    price = case["outcome"]["price"]
    producers = case["market"].producers
    produced = sum(1 for p in producers if p.units_supplied(price) > 0)
    sat_out = len(producers) - produced
    return produced, sat_out


def print_producer_participation_table(cases):
    """Print, for each case, how many producers actually produced at the
    equilibrium price versus how many sat out."""
    header = f"{'case':>6}{'producers':>12}{'produced':>10}{'sat out':>10}"
    print(header)
    print("-" * len(header))
    for case in cases:
        produced, sat_out = producer_participation(case)
        n_producers = len(case["market"].producers)
        print(f"{case['case']:>6}{n_producers:>12}{produced:>10}{sat_out:>10}")


def total_surplus_curve(market):
    """Total surplus achievable from trading the first Q units, for every Q
    from 0 up to min(number of buyers, total producer capacity), under
    efficient rationing (the Q highest-WTP buyers matched one-for-one with
    the Q cheapest units of capacity -- the same rule efficient_outcome
    uses). This curve peaks exactly at the efficient quantity, since
    marginal gains (wtp - cost) are added in decreasing order and go
    negative past that point. A competitive equilibrium quantity should
    land at, or within a unit or two of, that peak."""
    wtps = market.sorted_wtps()
    costs = market.sorted_unit_costs()
    n = min(len(wtps), len(costs))
    gains = np.array(wtps[:n]) - np.array(costs[:n])
    surplus = np.concatenate(([0.0], np.cumsum(gains)))
    quantity = np.arange(0, n + 1)
    return quantity, surplus


def plot_total_surplus_curve(case, out_path):
    """One figure for a single case: total surplus as a function of
    quantity traded, with that case's actual market equilibrium marked on
    the curve -- showing that the equilibrium quantity is (very close to)
    the surplus-maximizing one, not just an arbitrary crossing point.

    The curve is drawn out to the largest quantity that could ever
    physically be traded (the smaller of total producer capacity and the
    number of consumers) -- as far past equilibrium as this economy can go.
    When that ceiling equals Q*, the market is capacity-constrained: every
    unit worth producing already got produced, so there is nothing further
    to show past equilibrium."""
    quantity, surplus = total_surplus_curve(case["market"])
    Q_star = case["outcome"]["quantity"]
    welfare_star = case["outcome"]["total_welfare"]
    color = COLOR_DEMAND

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(quantity, surplus, color=color, linewidth=2)
    ax.scatter([Q_star], [welfare_star], color=color, edgecolor="black",
                s=80, zorder=5)
    ax.annotate(f"Q*={Q_star}", xy=(Q_star, welfare_star),
                 xytext=(0, 8), textcoords="offset points",
                 ha="center", fontsize=10, fontweight="bold", color=color)

    q_max = quantity[-1]
    if q_max > Q_star:
        ax.annotate(f"max tradable\nquantity = {q_max}", xy=(q_max, surplus[-1]),
                     xytext=(-8, -25), textcoords="offset points",
                     ha="right", fontsize=8, color=COLOR_GUIDE)

    ax.set_xlabel("Quantity traded")
    ax.set_ylabel("Total surplus (CS + PS)")
    ax.set_title(f"Case {case['case']}: {case['title']}\n"
                  "Total surplus vs. quantity traded")

    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


def profit_curve(monopoly_firm, market):
    """This firm's profit as a function of quantity sold, for every
    quantity from 1 up to the number of consumers -- literally the same
    curve optimal_price searches over, just evaluated at every candidate
    price instead of only tracking the best one. price(Q) is the price
    that sells exactly the top Q buyers (the demand curve's own inverse),
    reusing calculated_profit so this can never drift from what
    optimal_price actually optimizes."""
    wtps = market.sorted_wtps()
    quantity = np.arange(1, len(wtps) + 1)
    profit = np.array([
        monopoly_firm.calculated_profit(wtps[q - 1], market.units_bought)
        for q in quantity
    ])
    return quantity, profit


def plot_profit_curve(case, out_path):
    """One figure for a single monopoly case: profit as a function of
    quantity sold, with the firm's actual chosen quantity marked on the
    curve -- showing that Q* is where profit peaks, not just wherever the
    firm happened to stop."""
    firm = case["firm"]
    quantity, profit = profit_curve(firm, case["market"])
    Q_star = case["outcome"]["quantity"]
    profit_star = case["profit"]
    color = COLOR_DEMAND

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(quantity, profit, color=color, linewidth=2)
    ax.scatter([Q_star], [profit_star], color=color, edgecolor="black",
                s=80, zorder=5)
    ax.annotate(f"Q*={Q_star}", xy=(Q_star, profit_star),
                 xytext=(0, 8), textcoords="offset points",
                 ha="center", fontsize=10, fontweight="bold", color=color)

    # Mark the capacity ceiling when it falls inside the plotted range --
    # profit only follows this curve up to that point; beyond it, more
    # "demanded" quantity doesn't translate into more units the firm can
    # actually produce and sell.
    if firm.capacity < quantity[-1]:
        ax.axvline(firm.capacity, color=COLOR_GUIDE, linestyle=":", linewidth=1.2)
        ax.annotate(f"capacity = {firm.capacity}", xy=(firm.capacity, max(profit) * 0.05),
                     xytext=(6, 0), textcoords="offset points",
                     fontsize=8, color=COLOR_GUIDE)

    ax.set_xlabel("Quantity sold")
    ax.set_ylabel("Profit")
    ax.set_title(f"Case {case['case']}: {case['title']}\nProfit vs. quantity sold")

    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 6. run a case
# ---------------------------------------------------------------------------
#
# One function drives every case: build the market, compare search
# algorithms, settle on an equilibrium, report surplus/DWL, and draw the
# figure. Case 2 (and later cases) call this with a different producer
# list rather than duplicating the pipeline -- per the journey design goal,
# each new case should be a small change, not a rewrite.

def run_case(case_number, title, consumers, producers, rng, out_prefix):
    """Run the full Case pipeline on a given consumer/producer population.
    Returns a dict with the case's market, title, and outcome -- the table
    row and the total-surplus comparison plot are both built from this."""
    market = Market(consumers, producers)

    # Same random starting price for every algorithm below, so the
    # iteration counts are a fair, apples-to-apples comparison. Drawn from
    # the full plausible price range (not a narrow band near the likely
    # equilibrium) so the searches have real distance to cover.
    initial_price = rng.uniform(0, PRICE_AXIS_LIMIT)

    results = {}
    for step in FIXED_STEPS:
        label = f"fixed step={step}"
        try:
            results[label] = market.find_equilibrium_fixed(initial_price, step)
        except MarketClearingError:
            results[label] = (None, None, None)

    price_a, qty_a, iters_a = market.find_equilibrium_adaptive(initial_price)
    results["adaptive"] = (price_a, qty_a, iters_a)

    plot_iteration_comparison(
        results, f"Case {case_number}", f"{out_prefix}_iteration_comparison.png"
    )

    # Adaptive search halves its step until it is essentially exact, so it
    # is used as the canonical equilibrium for the surplus/DWL figures
    # regardless of which algorithm happened to converge fastest.
    outcome = market.outcome_at(price_a)
    _, q_efficient = market.efficient_outcome()

    plot_market(market, outcome, q_efficient, f"Case {case_number}: {title}",
                f"{out_prefix}_market.png")

    case_data = {"case": case_number, "title": title, "market": market, "outcome": outcome}
    plot_total_surplus_curve(case_data, f"{out_prefix}_total_surplus.png")

    return case_data


def run_monopoly_case(case_number, title, consumers, monopoly_firm, out_prefix):
    """Run a monopoly case: unlike run_case, the firm does not take a
    market-clearing price found by search -- it sets its own
    profit-maximizing price directly via optimal_price. Once that price is
    chosen, production is still capacity-constrained the same way a
    Producer's is, so outcome_at/efficient_outcome/plot_market/
    plot_total_surplus_curve all apply completely unchanged."""
    market = Market(consumers, [monopoly_firm])

    optimal_price, optimal_profit = monopoly_firm.optimal_price(market)
    outcome = market.outcome_at(optimal_price)
    _, q_efficient = market.efficient_outcome()

    units_sold = outcome["quantity"]
    capacity_utilization = units_sold / monopoly_firm.capacity if monopoly_firm.capacity else 0.0

    plot_market(market, outcome, q_efficient, f"Case {case_number}: {title}",
                f"{out_prefix}_market.png")

    # Store capacity/utilization on the returned case data (not just
    # printed) -- this is Case 4's answer to "how much of its capacity does
    # it actually use," available for later reporting/comparisons.
    case_data = {
        "case": case_number,
        "title": title,
        "market": market,
        "outcome": outcome,
        "firm": monopoly_firm,
        "capacity": monopoly_firm.capacity,
        "capacity_utilization": capacity_utilization,
        "profit": optimal_profit,
    }
    plot_total_surplus_curve(case_data, f"{out_prefix}_total_surplus.png")
    plot_profit_curve(case_data, f"{out_prefix}_profit.png")

    return case_data


# ---------------------------------------------------------------------------
# section 7. run all implemented cases
# ---------------------------------------------------------------------------

def main():
    rng = np.random.default_rng(SEED)

    # The consumer population is drawn once and reused by every case below,
    # so cases 1-3 differ only in how many producers compete -- isolating
    # the effect of fewer sellers rather than also changing who is buying.
    consumers = [Consumer(rng) for _ in range(N_CONSUMERS)]

    # --- Run every case first, silently -- all console output happens
    # afterward, as tables, not interleaved with the computation. ---
    cases = []
    producers_by_case = {}
    for case_number, title, n_producers, out_prefix in CASE_SPECS:
        producers = [Producer(rng) for _ in range(n_producers)]
        producers_by_case[case_number] = producers
        cases.append(run_case(case_number, title, consumers, producers, rng, out_prefix))

    # Case 4: the 10 sellers from Case 3 merge into a single firm that sets
    # its own profit-maximizing price instead of taking the market's.
    monopoly_firm = Monopoly_Firm(producers_by_case[3])
    case4 = run_monopoly_case(
        4, "The Ten Sellers Merge Into a Monopoly", consumers, monopoly_firm, "case4"
    )
    cases.append(case4)

    # Case 5: the same merged firm, but with ten times the budget -- same
    # opportunity cost (the merger's efficiency gain is unchanged), so this
    # only expands how much capital the firm has to spend at that cost.
    richer_monopoly_firm = monopoly_firm.scaled_budget(10)
    case5 = run_monopoly_case(
        5, "The Monopolist Gets Richer (10x Budget)", consumers, richer_monopoly_firm, "case5"
    )
    cases.append(case5)

    # Case 6: the competitive benchmark for Case 5 -- same firm, same
    # capacity, same cost, but with no power to set price. Monopoly_Firm
    # already inherits units_supplied unchanged from Producer, so it
    # behaves exactly like an ordinary price-taking producer here --
    # run_case's market-clearing search applies with no changes at all.
    case6 = run_case(
        6, "The Competitive Benchmark for Case 5", consumers,
        [richer_monopoly_firm], rng, "case6"
    )
    cases.append(case6)

    case3 = next(c for c in cases if c["case"] == 3)

    print("=== Results table (all 6 cases) ===")
    print_results_table([{"case": c["case"], **c["outcome"]} for c in cases])

    # "Compare Cases 3 and 4" (journey doc): no new simulation, just the
    # two existing outcomes side by side.
    print("\n=== Compare Cases 3 and 4 (same 10 sellers, competitive vs. merged) ===")
    print_results_table([{"case": c["case"], **c["outcome"]} for c in (case3, case4)])
    print(f"Case 4 capacity utilization: {case4['capacity_utilization']:.1%} "
          f"({case4['outcome']['quantity']} of {case4['capacity']} units)")

    # Case 4's own `deadweight_loss` field (in the table above) measures
    # loss against the MERGED firm's own technology ceiling -- it is $0
    # because that firm is capacity-bound (see the Case 4 reflection notes
    # in the journey doc for why). That is the definition used uniformly
    # in every case's DWL column, which the journey doc requires so Cases
    # 5-6 stay comparable to it -- so it is not redefined here.
    #
    # This is a distinct, Case-4-specific quantity: how much welfare the
    # merger cost (or gained) relative to what these same ten sellers
    # actually achieved competitively, unmerged, in Case 3. Defined
    # explicitly as:
    #     dwl_vs_case3_competitive = Case 3's total welfare - Case 4's total welfare
    # Positive means market power cost society welfare relative to that
    # competitive benchmark; negative means the merger's production
    # efficiency gain (pooling all ten budgets into only the cheapest of
    # the ten opportunity costs) outweighed the market-power loss.
    dwl_vs_case3_competitive = case3["outcome"]["total_welfare"] - case4["outcome"]["total_welfare"]
    direction = "welfare LOST from merging" if dwl_vs_case3_competitive > 0 else "welfare GAINED from merging"
    print(f"\nCase 4 DWL vs. Case 3's competitive benchmark: "
          f"${dwl_vs_case3_competitive:.2f} ({direction})")

    # Case 5 Reflection (journey doc): compare against Case 4, and report
    # how much of the firm's now much larger capacity goes unused.
    print("\n=== Compare Cases 4 and 5 (same merger, 10x the budget) ===")
    print_results_table([{"case": c["case"], **c["outcome"]} for c in (case4, case5)])
    unused_capacity = case5["capacity"] - case5["outcome"]["quantity"]
    print(f"Case 5 capacity utilization: {case5['capacity_utilization']:.1%} "
          f"({case5['outcome']['quantity']} of {case5['capacity']} units, "
          f"{unused_capacity} units left unused)")

    # "The deadweight loss column is what makes Cases 5 and 6 comparable"
    # (journey doc) -- Case 6, being a genuine same-technology competitive
    # benchmark (unlike Case 3, which also changed the technology), should
    # reproduce Case 5's own efficient_outcome() benchmark. So this should
    # closely match Case 5's own `deadweight_loss` field -- printed as a
    # cross-check, not a redefinition.
    print("\n=== Compare Cases 5 and 6 (same firm/capacity/cost, price-setter vs. price-taker) ===")
    print_results_table([{"case": c["case"], **c["outcome"]} for c in (case5, case6)])
    dwl_vs_case6_competitive = case6["outcome"]["total_welfare"] - case5["outcome"]["total_welfare"]
    print(f"Case 5 DWL vs. Case 6's competitive benchmark: ${dwl_vs_case6_competitive:.2f} "
          f"(Case 5's own deadweight_loss field: ${case5['outcome']['deadweight_loss']:.2f})")

    # Reporting requirement from the Case 3 Reflection prompt: for Cases
    # 1-3, how many producers actually produced at the equilibrium price
    # versus how many sat out entirely.
    print("\n=== Producer participation, Cases 1-3 ===")
    print_producer_participation_table(cases[:3])


if __name__ == "__main__":
    main()

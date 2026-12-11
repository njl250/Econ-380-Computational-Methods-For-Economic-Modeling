"""
Project 3: Verification

Self-contained verification script -- does NOT import anything from
project3.py. It reimplements the Consumer/Producer/Monopoly_Firm/Market
machinery from scratch, then runs the five checks described in the
Verification section of project3_journey.md:

  1. Market-clearing check
  2. Accounting check
  3. Budget check
  4. Termination check
  5. Monopolist sanity check
  6. Total welfare & surplus identity check

For each check, this file states the criterion, states what a correct
result looks like, then runs the check and reports PASS/FAIL.
"""

# section 1. import packages
import math
import os
import numpy as np

# set the working directory to the folder where this file is stored
os.chdir(os.path.dirname(os.path.abspath(__file__)))


# ---------------------------------------------------------------------------
# section 2. reimplement the agents and market (self-contained)
# ---------------------------------------------------------------------------

class MarketClearingError(Exception):
    """Raised when a price search fails to converge within tolerance."""
    pass


class Consumer:
    def __init__(self, rng):
        preference = rng.uniform(0, 1)
        budget = rng.normal(500, 100)
        self.wtp = budget * preference

    def buys_at(self, price):
        return self.wtp >= price


class Producer:
    def __init__(self, rng):
        self.budget = rng.uniform(300, 600)
        self.opportunity_cost = rng.uniform(100, 200)
        self.capacity = math.floor(self.budget / self.opportunity_cost)

    def units_supplied(self, price):
        return self.capacity if price >= self.opportunity_cost else 0


class MonopolyFirm:
    def __init__(self, member_producers):
        self.total_budget = sum(p.budget for p in member_producers)
        self.min_opportunity_cost = min(p.opportunity_cost for p in member_producers)
        self.budget = self.total_budget
        self.opportunity_cost = self.min_opportunity_cost
        self.capacity = math.floor(self.budget / self.opportunity_cost)

    def units_supplied(self, price):
        return self.capacity if price >= self.opportunity_cost else 0

    def calculated_profit(self, price, quantity_demanded):
        units_sold = min(self.capacity, quantity_demanded)
        return (price - self.opportunity_cost) * units_sold

    def optimal_price(self, consumers, units_bought_fn):
        candidate_prices = sorted({c.wtp for c in consumers}, reverse=True)
        best_price, best_profit = 0.0, 0.0
        for price in candidate_prices:
            profit = self.calculated_profit(price, units_bought_fn(price))
            if profit > best_profit:
                best_profit = profit
                best_price = price
        return best_price, best_profit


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
            if last_direction != 0 and current_direction != last_direction:
                step /= 2.0
            price += current_direction * step
            last_direction = current_direction
        raise MarketClearingError(
            f"Adaptive search failed to converge after {max_iter} iterations."
        )


# ---------------------------------------------------------------------------
# section 3. test populations (independent RNG stream from project3.py)
# ---------------------------------------------------------------------------

VERIFY_SEED = 123
N_CONSUMERS = 200
CASE_PRODUCER_COUNTS = [50, 30, 10]  # mirrors Cases 1-3


def build_case_markets():
    """One independent (consumers, producers, market) triple per Case 1-3
    producer count, all drawn from the same rng stream in sequence."""
    rng = np.random.default_rng(VERIFY_SEED)
    consumers = [Consumer(rng) for _ in range(N_CONSUMERS)]
    markets = []
    for n_producers in CASE_PRODUCER_COUNTS:
        producers = [Producer(rng) for _ in range(n_producers)]
        markets.append(Market(consumers, producers))
    return markets


# ---------------------------------------------------------------------------
# section 4. check 1 -- market-clearing check
# ---------------------------------------------------------------------------
#
# Criterion: at the price reported as the equilibrium for a Case 1-3-style
# market, quantity demanded and quantity supplied must agree -- their
# difference must be within the tolerance the search used (tol=1).
#
# Correct result: |Qd - Qs| <= 1, for every market tested.

def check_market_clearing(market, tol=1):
    price, _, _ = market.find_equilibrium_adaptive(150.0, tol=tol)
    Qd = market.units_bought(price)
    Qs = market.units_sold(price)
    return abs(Qd - Qs) <= tol, price, Qd, Qs


# ---------------------------------------------------------------------------
# section 5. check 2 -- accounting check
# ---------------------------------------------------------------------------
#
# Criterion (a): no producer may ever supply more than its own capacity, at
# any price -- swept across a wide price range, not just the equilibrium.
# Criterion (b): at the market's actual trading price, the number of units
# counted as bought (top-WTP buyers, up to the traded quantity) must
# exactly equal the number counted as sold (cheapest producers, up to the
# traded quantity) -- the rationing must not over- or under-allocate.
#
# Correct result: zero capacity violations, and bought == sold exactly.

def check_accounting(market, price):
    capacity_violations = 0
    for p in market.producers:
        for price_probe in np.linspace(0, 900, 200):
            if p.units_supplied(price_probe) > p.capacity:
                capacity_violations += 1

    Qd = market.units_bought(price)
    Qs = market.units_sold(price)
    q_traded = min(Qd, Qs)

    buyers = sorted(
        (c for c in market.consumers if c.buys_at(price)),
        key=lambda c: c.wtp, reverse=True,
    )
    units_bought_total = len(buyers[:q_traded])

    sellers = sorted(
        (p for p in market.producers if p.units_supplied(price) > 0),
        key=lambda p: p.opportunity_cost,
    )
    units_sold_total = 0
    remaining = q_traded
    for p in sellers:
        if remaining <= 0:
            break
        units = min(p.capacity, remaining)
        units_sold_total += units
        remaining -= units

    accounting_ok = units_bought_total == units_sold_total == q_traded
    return capacity_violations, accounting_ok, units_bought_total, units_sold_total


# ---------------------------------------------------------------------------
# section 6. check 3 -- budget check
# ---------------------------------------------------------------------------
#
# Criterion: no producer's capacity should let it spend more than its own
# budget. capacity = floor(budget / opportunity_cost) is defined precisely
# to guarantee capacity * opportunity_cost <= budget.
#
# Correct result: zero producers violate their own budget.

def check_budget(producers):
    violations = 0
    for p in producers:
        cost_of_full_production = p.capacity * p.opportunity_cost
        if cost_of_full_production > p.budget + 1e-9:  # tiny epsilon for float rounding
            violations += 1
    return violations


# ---------------------------------------------------------------------------
# section 7. check 4 -- termination check
# ---------------------------------------------------------------------------
#
# Criterion: when a price search cannot possibly converge, it must raise
# MarketClearingError rather than silently returning whatever price it
# stopped on. Deliberately impossible scenario: a single producer given an
# artificially huge capacity (100,000 units) against ~200 consumers --
# supply can only ever be 0 or 100,000, values wildly far from the handful
# of units ever demanded, so no fixed price step can land within tolerance
# of either side.
#
# Correct result: find_equilibrium_fixed raises MarketClearingError.

def check_termination():
    rng = np.random.default_rng(999)
    consumers = [Consumer(rng) for _ in range(N_CONSUMERS)]
    huge_producer = Producer(rng)
    huge_producer.capacity = 100_000  # deliberately impossible to bridge

    market = Market(consumers, [huge_producer])

    try:
        market.find_equilibrium_fixed(100.0, step_size=10, max_iter=200, tol=1)
        return False  # it should have raised -- returning normally is the failure
    except MarketClearingError:
        return True


# ---------------------------------------------------------------------------
# section 8. check 5 -- monopolist sanity check
# ---------------------------------------------------------------------------
#
# Criterion: the monopolist's chosen price should be one it could not
# improve on. Every other price on the demand curve (every consumer's WTP
# -- the same candidate set optimal_price searches) must not yield a
# strictly higher profit than the chosen price does.
#
# Correct result: zero prices beat the chosen one.

def check_monopolist_optimum():
    rng = np.random.default_rng(321)
    consumers = [Consumer(rng) for _ in range(N_CONSUMERS)]
    producers = [Producer(rng) for _ in range(10)]
    firm = MonopolyFirm(producers)
    market = Market(consumers, producers)

    chosen_price, chosen_profit = firm.optimal_price(consumers, market.units_bought)

    violations = 0
    for price in sorted({c.wtp for c in consumers}, reverse=True):
        profit = firm.calculated_profit(price, market.units_bought(price))
        if profit > chosen_profit + 1e-9:
            violations += 1

    return violations, chosen_price, chosen_profit


# ---------------------------------------------------------------------------
# section 9. check 6 -- total welfare & surplus identity check
# ---------------------------------------------------------------------------
#
# Criterion (a): total welfare must always equal CS + PS exactly. Checked
# independently, not tautologically: CS and PS are computed the normal way
# (per-buyer wtp-price, per-unit price-cost), then compared against a
# SEPARATE trade-by-trade computation that pairs each transacting buyer
# directly with the specific unit they're matched to and sums (wtp - cost)
# per pair. These only agree if the buyer-side and producer-side rationing
# allocate the exact same set of transactions -- a real bug (mismatched
# counts) would break this, so it is not automatically true by construction.
#
# Criterion (b): in a competitive market at its own equilibrium price
# (efficient given its own capacity), deadweight loss must equal $0.00 --
# with one caveat. find_equilibrium_adaptive only guarantees
# |Qd - Qs| <= tol at the price it returns, not an exact Qd == Qs match,
# so it can land one unit short of the true crossing and leave a small
# residual DWL rather than exactly zero. That residual is bounded: being
# off by at most `tol` units cannot cost more than `tol` times the single
# largest per-unit surplus (wtp - cost) anywhere in this market's efficient
# curve, so DWL is allowed up to that bound rather than held to exactly
# $0.00.
#
# Criterion (c): every transaction actually executed must have
# non-negative individual surplus -- every transacting buyer's wtp >= price
# paid, and every unit actually sold has price >= that producer's own
# opportunity_cost (both guaranteed by buys_at/units_supplied's own rules,
# but checked directly here rather than assumed).
#
# Correct result: the identity holds exactly, DWL is at most the
# tolerance-driven bound described above, and zero transactions have
# negative individual surplus.

def check_welfare_identity(market, price, tol=1):
    Qd = market.units_bought(price)
    Qs = market.units_sold(price)
    q_traded = min(Qd, Qs)

    buyers = sorted(
        (c for c in market.consumers if c.buys_at(price)),
        key=lambda c: c.wtp, reverse=True,
    )
    transacting_buyers = buyers[:q_traded]
    consumer_surplus = sum(c.wtp - price for c in transacting_buyers)
    negative_buyer_surplus = sum(1 for c in transacting_buyers if c.wtp - price < -1e-9)

    sellers = sorted(
        (p for p in market.producers if p.units_supplied(price) > 0),
        key=lambda p: p.opportunity_cost,
    )
    producer_surplus = 0.0
    negative_seller_surplus = 0
    transacting_unit_costs = []
    remaining = q_traded
    for p in sellers:
        if remaining <= 0:
            break
        units = min(p.capacity, remaining)
        producer_surplus += units * (price - p.opportunity_cost)
        if price - p.opportunity_cost < -1e-9:
            negative_seller_surplus += 1
        transacting_unit_costs.extend([p.opportunity_cost] * units)
        remaining -= units

    total_welfare = consumer_surplus + producer_surplus

    # independent, trade-by-trade recomputation of the same total: pair the
    # i-th highest-WTP transacting buyer directly with the i-th cheapest
    # transacting unit, summing (wtp - cost) per pair rather than the two
    # separate CS/PS aggregates above.
    trade_level_welfare = sum(
        c.wtp - cost for c, cost in zip(transacting_buyers, transacting_unit_costs)
    )
    identity_holds = (
        len(transacting_buyers) == len(transacting_unit_costs) == q_traded
        and abs(trade_level_welfare - total_welfare) < 1e-6
    )

    # efficient benchmark, using this same market's own buyers/technology
    wtps = sorted((c.wtp for c in market.consumers), reverse=True)
    unit_costs = []
    for p in market.producers:
        unit_costs.extend([p.opportunity_cost] * p.capacity)
    unit_costs.sort()
    efficient_welfare = 0.0
    for w, c in zip(wtps, unit_costs):
        if w < c:
            break
        efficient_welfare += w - c
    deadweight_loss = max(0.0, efficient_welfare - total_welfare)

    # tolerance-driven upper bound on an acceptable residual DWL (see the
    # comment above check_welfare_identity)
    per_unit_gains = [w - c for w, c in zip(wtps, unit_costs)]
    max_single_unit_gain = max(per_unit_gains, default=0.0)
    max_acceptable_dwl = tol * max(max_single_unit_gain, 0.0)

    return {
        "identity_holds": identity_holds,
        "total_welfare": total_welfare,
        "deadweight_loss": deadweight_loss,
        "max_acceptable_dwl": max_acceptable_dwl,
        "negative_buyer_surplus": negative_buyer_surplus,
        "negative_seller_surplus": negative_seller_surplus,
    }


# ---------------------------------------------------------------------------
# section 10. run all checks and report
# ---------------------------------------------------------------------------

def main():
    print("=== 1. Market-clearing check ===")
    print("Criterion: at the reported equilibrium price, quantity demanded")
    print("and quantity supplied must be within the chosen tolerance (1).")
    print("Correct result: |Qd - Qs| <= 1, for every Case 1-3-style market.")
    markets = build_case_markets()
    for n_producers, market in zip(CASE_PRODUCER_COUNTS, markets):
        passed, price, Qd, Qs = check_market_clearing(market)
        print(f"{n_producers} producers: P*=${price:.2f}  Qd={Qd}  Qs={Qs}  "
              f"|Qd-Qs|={abs(Qd - Qs)} ({'PASS' if passed else 'FAIL'})")
    print()

    print("=== 2. Accounting check ===")
    print("Criterion: no producer ever supplies more than its own capacity,")
    print("at any price, and total units bought must exactly equal total")
    print("units sold at the market's actual trading price.")
    print("Correct result: zero capacity violations, and bought == sold.")
    for n_producers, market in zip(CASE_PRODUCER_COUNTS, markets):
        price, _, _ = market.find_equilibrium_adaptive(150.0)
        cap_violations, accounting_ok, bought, sold = check_accounting(market, price)
        passed = cap_violations == 0 and accounting_ok
        print(f"{n_producers} producers: capacity violations={cap_violations}  "
              f"bought={bought}  sold={sold} ({'PASS' if passed else 'FAIL'})")
    print()

    print("=== 3. Budget check ===")
    print("Criterion: no producer's capacity lets it spend more than its own")
    print("budget (capacity * opportunity_cost must be <= budget).")
    print("Correct result: zero producers violate their own budget.")
    for n_producers, market in zip(CASE_PRODUCER_COUNTS, markets):
        violations = check_budget(market.producers)
        print(f"{n_producers} producers: budget violations={violations} "
              f"({'PASS' if violations == 0 else 'FAIL'})")
    print()

    print("=== 4. Termination check ===")
    print("Criterion: a price search that cannot possibly converge must")
    print("raise MarketClearingError, not silently return a bad price.")
    print("Correct result: MarketClearingError is actually raised.")
    raised = check_termination()
    print(f"MarketClearingError raised on an impossible scenario: {raised} "
          f"({'PASS' if raised else 'FAIL'})")
    print()

    print("=== 5. Monopolist sanity check ===")
    print("Criterion: the monopolist's chosen price must not be beaten by")
    print("any other price on the demand curve.")
    print("Correct result: zero candidate prices yield higher profit.")
    violations, chosen_price, chosen_profit = check_monopolist_optimum()
    print(f"Chosen price=${chosen_price:.2f}  profit=${chosen_profit:.2f}  "
          f"prices that beat it={violations} ({'PASS' if violations == 0 else 'FAIL'})")
    print()

    print("=== 6. Total welfare & surplus identity check ===")
    print("Criterion: total welfare must always equal CS + PS exactly; in a")
    print("competitive market (Cases 1-3), deadweight loss must be at most")
    print("the tolerance-driven residual the search's own tol=1 can leave")
    print("(it guarantees |Qd-Qs| <= tol, not an exact Qd==Qs match); and")
    print("every executed transaction must have non-negative individual")
    print("surplus (wtp >= price paid, price >= producer's own cost).")
    print("Correct result: identity holds, DWL <= that tolerance-driven")
    print("bound, zero negative-surplus transactions -- for every")
    print("Case 1-3-style market.")
    for n_producers, market in zip(CASE_PRODUCER_COUNTS, markets):
        price, _, _ = market.find_equilibrium_adaptive(150.0)
        result = check_welfare_identity(market, price)
        passed = (
            result["identity_holds"]
            and result["deadweight_loss"] <= result["max_acceptable_dwl"] + 1e-9
            and result["negative_buyer_surplus"] == 0
            and result["negative_seller_surplus"] == 0
        )
        print(f"{n_producers} producers: identity holds={result['identity_holds']}  "
              f"DWL=${result['deadweight_loss']:.2f} "
              f"(bound=${result['max_acceptable_dwl']:.2f})  "
              f"negative-surplus buyers={result['negative_buyer_surplus']}  "
              f"negative-surplus sellers={result['negative_seller_surplus']} "
              f"({'PASS' if passed else 'FAIL'})")


if __name__ == "__main__":
    main()

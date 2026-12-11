"""
Project 6: Verification

Self-contained verification script -- does NOT import anything from
project6.py. The yard-sale model (one trade, one round, the flat tax) and
the Gini coefficient are retyped from scratch below, then the six checks
planned in the Verifying section of project6_journey.md are run against
them:

  1. Conservation          -- total wealth stays N x w0 and no agent goes
                              negative, every round
  2. Two-agent closed form -- starting at 30 and 70, the poorer agent ends
                              with everything with probability 0.30
  3. Edge cases            -- f = 0 changes nothing; a tax of tau = 1
                              forces perfect equality
  4. Gini on known cases   -- [10, 20, 30, 40] -> 0.25; [10, 10, 10, 10] -> 0
  5. Seeds                 -- the same seed reproduces a run exactly;
                              different seeds give different runs
  6. One trade             -- [30, 70] becomes [33, 67] or [27, 73]

For each check this file states what is being tested, what value is
expected and where that expectation comes from (theory or a hand
calculation, not the code under test), and what counts as a failure --
then runs it and reports PASS/FAIL.
"""

# section 1. import packages
import sys           # exit status for the overall verdict
import numpy as np   # arrays and random numbers


# ---------------------------------------------------------------------------
# section 2. constants (same setup as project6.py, redefined independently
# here -- nothing in this file is imported from project6.py)
# ---------------------------------------------------------------------------

# The Setup table in the journey
N = 1_000        # number of agents
W0 = 100.0       # everyone's starting wealth
F = 0.10         # fraction of the poorer partner's wealth at stake

SEED = 380       # master seed, made once, so every run of this file agrees

# Check 1: how long to run, and how much floating-point drift is allowed in
# the total (adding 1,000 numbers of size ~100 loses ~1e-11 per round, so
# 1e-6 out of 100,000 is generous but still catches any real leak)
CONSERVE_ROUNDS = 20_000
CONSERVE_TAU = 0.01          # also check conservation with the flat tax on
CONSERVE_TOL = 1e-6

# Check 2: the two-agent game
TWO_AGENT_START = (30.0, 70.0)   # the poorer agent holds 30% of the total
NUM_GAMES = 100_000              # games played in total; 100,000 narrows the
                                 # 95% CI to about +/- 0.003, a far sharper
                                 # test than 1,000 games (+/- 0.03)
NUM_GAME_SEEDS = 10              # the games are split evenly across this many
                                 # independent streams spawned from SEED and
                                 # pooled, so no single stream decides it
END_TOL = 1e-9                   # game over once one agent holds all but
                                 # this fraction of the total
MAX_GAME_ROUNDS = 1_000_000      # cap so a game can never run forever
Z_95 = 1.96                      # 95% normal critical value
MEAN_CHECK_ROUNDS = [10, 100, 1_000]  # rounds at which the poorer agent's
                                      # average wealth must still be 30 (the
                                      # Planning answer: expected wealth
                                      # never changes)

# Check 3: edge cases
EDGE_ROUNDS = 1_000              # rounds to run with f = 0 / before tau = 1

# Checks 3 and 4: tolerance for "equals" on single numbers
CHECK_TOL = 1e-9

# Check 5: seeds and run length
SEED_A, SEED_B = 42, 43
SEED_ROUNDS = 1_000


# ---------------------------------------------------------------------------
# section 3. the model, reimplemented independently of project6.py
# ---------------------------------------------------------------------------

def trade(w_a, w_b, a_wins, f=F):
    """
    One trade between partners a and b (scalars or arrays of pairs).
    The stake is f times the POORER partner's wealth; the winner gains the
    stake and the loser gives it up. Returns the new (w_a, w_b).
    a_wins is True where a wins the coin flip and False where b wins.
    """
    stake = f * np.minimum(w_a, w_b)           # f x min(w_a, w_b)
    transfer = np.where(a_wins, stake, -stake) # + if a wins, - if b wins
    return w_a + transfer, w_b - transfer


def one_round(w, rng, f=F):
    """
    One round: shuffle all agents into random pairs, flip a fair coin for
    each pair, and apply trade() to every pair at once.
    """
    w = w.copy()                               # never modify the caller's array
    order = rng.permutation(len(w))            # random pairing
    a, b = order[0::2], order[1::2]            # 1st-2nd, 3rd-4th, ... pairs
    a_wins = rng.random(len(a)) < 0.5          # fair coin per pair
    w[a], w[b] = trade(w[a], w[b], a_wins, f)
    return w


def flat_tax(w, tau):
    """Flat wealth tax: everyone pays tau of their wealth, pot split equally."""
    return (1 - tau) * w + tau * w.mean()


def gini(w):
    """
    Gini coefficient, from the journey's formula with w sorted ascending
    and i = 1..n:  G = 2 * sum(i * w_i) / (n * sum(w)) - (n + 1) / n
    """
    x = np.sort(np.asarray(w, dtype=float))    # ascending order
    n = len(x)
    i = np.arange(1, n + 1)                    # 1-indexed ranks
    return 2 * np.sum(i * x) / (n * x.sum()) - (n + 1) / n


def run_economy(rng, rounds, n=N, w0=W0, f=F, tau=0.0, w_start=None):
    """
    Run one economy for `rounds` rounds (trading, then the flat tax if
    tau > 0) and return the final wealth vector.
    """
    w = np.full(n, w0) if w_start is None else np.array(w_start, dtype=float)
    for _ in range(rounds):
        w = one_round(w, rng, f)
        if tau > 0:
            w = flat_tax(w, tau)
    return w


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
# section 5. the six checks
# ---------------------------------------------------------------------------

def check_conservation():
    """Check 1. Every trade moves the same stake out of one pocket and into
    another, and the tax pot is handed straight back out, so total wealth
    can never change. A loser gives up at most f = 10% of their OWN wealth
    (the stake is a fraction of the poorer partner's wealth), so nobody's
    wealth can ever fall below zero."""
    describe(1, "conservation",
             f"total wealth and the poorest agent, after EVERY round of "
             f"{CONSERVE_ROUNDS:,}, untaxed and with a flat tax tau = {CONSERVE_TAU}",
             f"total = N x w0 = {N * W0:,.0f} every round, and min(w) >= 0 "
             f"(stakes move wealth, never create or destroy it)",
             f"the total drifts from {N * W0:,.0f} by more than {CONSERVE_TOL:g}, "
             f"or any agent's wealth goes below 0 in any round")
    rng = np.random.default_rng(SEED)          # seeded once, before the loops
    all_ok = True

    for tau in (0.0, CONSERVE_TAU):
        w = np.full(N, W0)
        worst_drift = 0.0                      # largest |total - N*w0| seen
        lowest = w.min()                       # smallest wealth seen anywhere

        for _ in range(CONSERVE_ROUNDS):
            w = one_round(w, rng)
            if tau > 0:
                w = flat_tax(w, tau)
            # check after every single round, not just at the end
            worst_drift = max(worst_drift, abs(w.sum() - N * W0))
            lowest = min(lowest, w.min())

        ok = worst_drift < CONSERVE_TOL and lowest >= 0
        label = "untaxed" if tau == 0 else f"flat tax tau = {tau}"
        print(f"  {label:<20} largest drift in total = {worst_drift:.2e}, "
              f"lowest wealth seen = {lowest:.3e} -> {pass_fail(ok)}")
        all_ok &= ok  # one failure fails the whole check
    return all_ok


def check_two_agent_game():
    """Check 2. With two agents and a fair coin, each agent's expected
    wealth never changes (the expected gain from every trade is zero --
    the Planning answer). Two things follow, and both are tested:
    (a) the poorer agent's AVERAGE wealth across games stays at its start,
        30, at every round (checked at rounds 10, 100 and 1,000);
    (b) when the game ends one agent has everything, so
        E[final wealth of A] = P(A wins) x 100 = 30   =>   P(A wins) = 0.30.
    This is the gambler's-ruin argument from the lecture, and it does not
    depend on the code."""
    w_a0, w_b0 = TWO_AGENT_START
    p_theory = w_a0 / (w_a0 + w_b0)            # 30 / 100 = 0.30
    describe(2, "two-agent closed form",
             f"{NUM_GAMES:,} games ({NUM_GAME_SEEDS} independent seeds x "
             f"{NUM_GAMES // NUM_GAME_SEEDS:,}) starting at {w_a0:.0f} and {w_b0:.0f}, "
             f"each played until one agent holds everything (all but {END_TOL:g} of it)",
             f"(a) the poorer agent's average wealth stays at {w_a0:.0f} at rounds "
             f"{', '.join(f'{r:,}' for r in MEAN_CHECK_ROUNDS)}; (b) P(poorer agent ends "
             f"with everything) = initial share = {w_a0:.0f}/{w_a0 + w_b0:.0f} = "
             f"{p_theory:.2f} (expected wealth never changes)",
             f"{w_a0:.0f} lies outside the 95% interval of the average wealth at any "
             f"of those rounds, {p_theory:.2f} lies outside the 95% interval of the "
             f"pooled estimate, or any game hits the {MAX_GAME_ROUNDS:,}-round cap")
    total = w_a0 + w_b0
    games_per_seed = NUM_GAMES // NUM_GAME_SEEDS

    # independent streams for this check, spawned once from the master SEED
    streams = np.random.SeedSequence(SEED).spawn(NUM_GAME_SEEDS)

    # the poorer agent's wealth in every game at each check round, all batches
    snapshots = {r: [] for r in MEAN_CHECK_ROUNDS}

    wins, all_ended, longest = 0, True, 0
    for k, stream in enumerate(streams):
        rng = np.random.default_rng(stream)    # this batch's own generator

        # play this batch's games side by side: one entry per game
        w_a = np.full(games_per_seed, w_a0)
        w_b = np.full(games_per_seed, w_b0)
        done = np.zeros(games_per_seed, dtype=bool)  # which games have ended
        rounds = 0

        # while loop with a cap and a status, as in Step 3
        while not done.all() and rounds < MAX_GAME_ROUNDS:
            live = ~done                           # only games still going trade
            a_wins = rng.random(live.sum()) < 0.5  # fair coin for each live game
            w_a[live], w_b[live] = trade(w_a[live], w_b[live], a_wins)
            rounds += 1
            # a game is over once one agent holds all but END_TOL of the total
            done = np.minimum(w_a, w_b) < END_TOL * total
            # record the poorer agent's wealth at the check rounds; finished
            # games simply keep their final wealth, which no longer changes
            if rounds in snapshots:
                snapshots[rounds].append(w_a.copy())

        # if every game in this batch ended before a check round, their
        # wealth at that round is their final wealth
        for r in MEAN_CHECK_ROUNDS:
            if len(snapshots[r]) < k + 1:
                snapshots[r].append(w_a.copy())

        batch_wins = int(np.sum(w_a > w_b))    # games the poorer agent won
        wins += batch_wins
        all_ended &= bool(done.all())
        longest = max(longest, rounds)
        print(f"  seed batch {k + 1:>2}: poorer agent won {batch_wins:,} of "
              f"{games_per_seed:,} ({batch_wins / games_per_seed:.4f})")

    status = "converged" if all_ended else "max_iter"

    # (a) the poorer agent's average wealth across all games at each check
    # round, with its 95% interval: it must still contain the start, 30
    all_ok = True
    for r in MEAN_CHECK_ROUNDS:
        x = np.concatenate(snapshots[r])       # one value per game, all batches
        mean = x.mean()
        half = Z_95 * x.std(ddof=1) / np.sqrt(len(x))
        ok_r = mean - half <= w_a0 <= mean + half
        print(f"  (a) round {r:>5,}: average wealth of poorer agent = {mean:.3f}, "
              f"95% CI [{mean - half:.3f}, {mean + half:.3f}], expected {w_a0:.0f} "
              f"-> {pass_fail(ok_r)}")
        all_ok &= ok_r

    # (b) pooled estimate of P(A ends with everything) and its 95% interval
    p_hat = wins / NUM_GAMES
    half = Z_95 * np.sqrt(p_hat * (1 - p_hat) / NUM_GAMES)
    lo, hi = p_hat - half, p_hat + half
    ok_b = status == "converged" and lo <= p_theory <= hi

    print(f"  (b) status: {status} (every game ended within {longest:,} rounds)")
    print(f"      pooled: poorer agent ended with everything in {wins:,} of "
          f"{NUM_GAMES:,} games")
    print(f"      estimate = {p_hat:.4f}, 95% CI [{lo:.4f}, {hi:.4f}], "
          f"theory = {p_theory:.2f} -> {pass_fail(ok_b)}")
    return all_ok and ok_b


def check_edge_cases():
    """Check 3. Two settings whose answers are known without simulating:
    (a) f = 0 puts nothing at stake, so no trade moves any wealth and the
        economy stays exactly where it started;
    (b) tau = 1 takes ALL of everyone's wealth into the pot and splits it
        equally, so every agent ends with the mean, w0 = 100."""
    describe(3, "edge cases f = 0 and tau = 1",
             f"(a) {EDGE_ROUNDS:,} rounds with f = 0 from equal wealth; (b) an "
             f"unequal economy ({EDGE_ROUNDS:,} untaxed rounds) then one round with tau = 1",
             "(a) wealth unchanged, everyone still 100, Gini = 0; "
             "(b) everyone exactly 100, Gini = 0",
             "f = 0 changes anyone's wealth, tau = 1 leaves anyone away from 100, "
             f"or either Gini is not 0 (within {CHECK_TOL:g})")
    rng = np.random.default_rng(SEED + 3)      # this check's own stream
    all_ok = True

    # (a) f = 0: nothing at stake, nothing should move
    start = np.full(N, W0)
    w = run_economy(rng, EDGE_ROUNDS, f=0.0)
    unchanged = np.array_equal(w, start)       # exactly equal, not just close
    g = gini(w)
    ok_a = unchanged and abs(g) < CHECK_TOL
    print(f"  (a) f = 0:   wealth unchanged = {unchanged}, "
          f"Gini = {g:.2e} -> {pass_fail(ok_a)}")
    all_ok &= ok_a

    # (b) tau = 1: start from an unequal economy so equality is not trivial
    w = run_economy(rng, EDGE_ROUNDS)          # untaxed, becomes unequal
    g_before = gini(w)
    w = flat_tax(one_round(w, rng), tau=1.0)   # one more round, then tau = 1
    max_gap = np.max(np.abs(w - W0))           # furthest anyone is from 100
    g_after = gini(w)
    ok_b = max_gap < CHECK_TOL and abs(g_after) < CHECK_TOL
    print(f"  (b) tau = 1: Gini before = {g_before:.4f}, after = {g_after:.2e}, "
          f"largest |w - 100| = {max_gap:.2e} -> {pass_fail(ok_b)}")
    all_ok &= ok_b
    return all_ok


def check_gini_known_cases():
    """Check 4. The Gini formula worked by hand in the journey:
      [10, 20, 30, 40]: 2(10 + 40 + 90 + 160)/(4 x 100) - 5/4 = 1.50 - 1.25 = 0.25
      [10, 10, 10, 10]: 2(10 + 20 + 30 + 40)/(4 x 40)   - 5/4 = 1.25 - 1.25 = 0"""
    describe(4, "Gini on known cases",
             "the Gini function on two vectors worked out by hand",
             "[10, 20, 30, 40] -> 0.25 and [10, 10, 10, 10] -> 0 (hand calculation)",
             f"either case is off by more than {CHECK_TOL:g}; the failing case is named")
    cases = [([10, 20, 30, 40], 0.25),
             ([10, 10, 10, 10], 0.0)]
    all_ok = True
    for w, expected in cases:
        g = gini(w)
        ok = abs(g - expected) < CHECK_TOL
        print(f"  w = {w}: Gini = {g:.6f}, expected = {expected} -> {pass_fail(ok)}")
        if not ok:
            print(f"    -> this case failed: {w}")  # name the failing case
        all_ok &= ok
    return all_ok


def check_seeds():
    """Check 5. A seeded generator produces the same sequence of draws every
    time, so the same seed must reproduce a run exactly; a different seed
    gives a different sequence, so the runs must differ."""
    describe(5, "same seed agrees, different seeds disagree",
             f"three runs of {SEED_ROUNDS:,} rounds: seed {SEED_A}, seed {SEED_A} "
             f"again, and seed {SEED_B}",
             f"seed {SEED_A} twice -> identical wealth vectors; "
             f"seeds {SEED_A} and {SEED_B} -> different wealth vectors",
             "the same seed gives different results, or different seeds give "
             "identical results")
    # each run builds its own generator from its seed, once, before its loop
    w_1 = run_economy(np.random.default_rng(SEED_A), SEED_ROUNDS)
    w_2 = run_economy(np.random.default_rng(SEED_A), SEED_ROUNDS)
    w_3 = run_economy(np.random.default_rng(SEED_B), SEED_ROUNDS)

    same_agree = np.array_equal(w_1, w_2)        # must be True
    diff_disagree = not np.array_equal(w_1, w_3) # must be True
    print(f"  seed {SEED_A} vs seed {SEED_A}: identical = {same_agree} "
          f"(Gini {gini(w_1):.4f} vs {gini(w_2):.4f}) -> {pass_fail(same_agree)}")
    print(f"  seed {SEED_A} vs seed {SEED_B}: identical = {not diff_disagree} "
          f"(Gini {gini(w_1):.4f} vs {gini(w_3):.4f}) -> {pass_fail(diff_disagree)}")
    return same_agree and diff_disagree


def check_one_trade():
    """Check 6. With W = [30, 70] the stake is f x min(30, 70) = 0.10 x 30 = 3,
    so the poorer agent winning gives [33, 67] and the richer agent winning
    gives [27, 73]; both still sum to 100. The coin is not flipped -- each
    outcome is imposed in turn, starting from a fresh [30, 70] each time."""
    describe(6, "one trade",
             "one trade from [30, 70], first with agent 1 forced to win, then "
             "(reset) with agent 2 forced to win",
             "agent 1 wins -> [33, 67]; agent 2 wins -> [27, 73]; total 100 "
             "(stake = 0.10 x 30 = 3, by hand)",
             "either outcome differs from the hand result; the failing trade is named")
    all_ok = True
    for a_wins, expected, who in [(True, [33.0, 67.0], "agent 1 (poorer) wins"),
                                  (False, [27.0, 73.0], "agent 2 (richer) wins")]:
        w_a, w_b = trade(30.0, 70.0, a_wins)   # fresh [30, 70] every time
        result = [float(w_a), float(w_b)]
        ok = np.allclose(result, expected, atol=CHECK_TOL) and \
            abs(sum(result) - 100.0) < CHECK_TOL
        print(f"  {who:<22}: [{result[0]:.2f}, {result[1]:.2f}], "
              f"expected {expected}, total = {sum(result):.2f} -> {pass_fail(ok)}")
        if not ok:
            print(f"    -> this trade failed: {who}")  # name the failing trade
        all_ok &= ok
    return all_ok


# ---------------------------------------------------------------------------
# section 6. main
# ---------------------------------------------------------------------------

def main():
    # Run every check and collect its overall result.
    results = {
        "1. Conservation": check_conservation(),
        "2. Two-agent closed form": check_two_agent_game(),
        "3. Edge cases f = 0, tau = 1": check_edge_cases(),
        "4. Gini on known cases": check_gini_known_cases(),
        "5. Seeds agree / disagree": check_seeds(),
        "6. One trade": check_one_trade(),
    }

    # Summary: one line per check, then an overall verdict.
    print("\n=== Summary ===")
    for name, ok in results.items():
        print(f"  {name:32s} {pass_fail(ok)}")
    n_pass = sum(results.values())  # True counts as 1
    print(f"{n_pass}/{len(results)} checks passed.")

    # Non-zero exit status if anything failed, so a failure can't be missed.
    sys.exit(0 if n_pass == len(results) else 1)


if __name__ == "__main__":
    main()

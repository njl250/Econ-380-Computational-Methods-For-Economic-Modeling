"""
Project 6, Setup through Step 5: Fair trades, unfair world?

A thousand people each start with the same wealth. Every round, everyone
is paired with a random partner and the pair flips a fair coin; the loser
hands the winner 10% of the POORER partner's wealth. No one produces
anything, no trade is rigged, and total wealth never changes. This is
the yard-sale model (Hayes 2002; Boghosian et al.).

Setup fixes N = 1,000 agents, w0 = 100, f = 0.10, and 10,000 rounds
(20,000 for the long view), and defines the two inequality measures: the
Gini coefficient and the top-10 share. Both are checked on vectors whose
answers are known.

Step 1 writes one_round(w, rng) and tests it on a four-agent economy:
print the wealth before and after, and check that total wealth did not
change.

Step 2 runs one economy for 20,000 rounds, records the Gini and top-10
share every 200 rounds and plots both against rounds, draws the wealth
distribution at rounds 0, 1,000, 5,000 and 20,000 as log-scale histograms
with the mean and median marked, and reports the end-of-run statistics
against the Step 0 prediction.

Step 3 replicates. Part A runs 30 independent economies for 5,000 rounds
and reports the mean Gini with its standard error and 95% interval; it
plots the sampling distribution of the mean Gini against the normal curve
the Central Limit Theorem predicts, and a Law of Large Numbers plot in
which the running average of agents' wealth settles on 100. Part B runs
another 30 economies, each in a while loop (cap 10,000 rounds) until the
ten richest hold half of all wealth, and reports the distribution of that
time. A coverage plot shows 20 separate 95% intervals against the true mean.

Step 4 adds a flat wealth tax, w = (1 - tau) * w + tau * mean(w), sweeps
tau over seven rates (30 economies x 10,000 rounds each), and finds the
smallest tau that keeps the Gini below 0.5, with its interval.

Step 5 tests a progressive tax (0% below 100, 1% from 100 to 200, 3% above
200, pot split equally). It measures the effective rate -- dollars
collected per round as a share of all wealth -- and compares the
progressive tax with a flat tax at that matched rate.
"""

# section 1. import packages
import os
from concurrent.futures import ProcessPoolExecutor  # run economies on all CPU cores
from functools import partial                       # fix extra arguments for workers
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
# set the working directory to the folder where this file is stored
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("figures", exist_ok=True)


# ---------------------------------------------------------------------------
# section 2. constants (The Setup)
# ---------------------------------------------------------------------------

N = 1_000              # number of agents (even, so everyone gets a partner)
W0 = 100.0             # everyone's starting wealth
F = 0.10               # fraction of the poorer partner's wealth at stake
ROUNDS = 10_000        # rounds of trading
ROUNDS_LONG = 20_000   # rounds of trading for the long view

SEED = 380             # fixed seed so every run of this file is reproducible

# Step 2 recording settings
RECORD_EVERY = 200                          # record Gini and top-10 share this often
SNAPSHOT_ROUNDS = [0, 1_000, 5_000, 20_000] # rounds at which to save the full distribution
REPORT_ROUNDS = [1_000, 5_000, 10_000, 20_000]  # rounds at which to report the Gini
POOR_LINE = 1.0                             # "holding less than 1 unit"

# Step 3 settings
NUM_ECONOMIES = 30          # independent economies in each part of Step 3
ROUNDS_REPLICATE = 5_000    # rounds per economy in Part A
TARGET_TOP10 = 0.50         # Part B stops when the top 10 hold half of all wealth
TOL = 1e-9                  # Part B: "half" means top-10 share >= 0.50 - TOL
MAX_ITER = 10_000           # Part B: iteration cap on the while loop
NUM_BOOTSTRAP = 10_000      # resamples used to draw the sampling distribution
NUM_SAMPLES = 20            # CI coverage plot: number of separate samples...
SAMPLE_SIZE = NUM_ECONOMIES # ...each the same size as Part A (30 economies)

# Step 4 settings: a flat wealth tax
TAUS = [0, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05]  # tax rates to sweep
ROUNDS_TAX = ROUNDS         # 10,000 rounds per economy
GINI_TARGET = 0.5           # find the smallest tau that keeps the Gini below this

# Step 5 settings: a progressive wealth tax. Each agent's whole wealth is
# taxed at the rate of the bracket they are in this round:
#   w < 100        -> 0%
#   100 <= w < 200 -> 1%
#   w >= 200       -> 3%
BRACKET_EDGES = [100.0, 200.0]     # lower edges of brackets 2 and 3
BRACKET_RATES = [0.0, 0.01, 0.03]  # rates for brackets 1, 2 and 3
ROUNDS_PROG = ROUNDS               # 10,000 rounds per economy

# Step 0 predictions, committed to before any coding
PRED_GINI = 0.95
PRED_TOP10 = 0.90


# ---------------------------------------------------------------------------
# section 3. inequality measures (The Setup)
# ---------------------------------------------------------------------------

def compute_gini(w):
    """
    Gini coefficient: 0 is perfect equality, 1 is one person holding
    everything. With w sorted ascending and i = 1..n,
        G = 2 * sum(i * w_i) / (n * sum(w)) - (n + 1) / n
    """
    # 1. sort wealth in ascending order (w_1 <= w_2 <= ... <= w_n)
    sorted_w = np.sort(w)
    n = len(sorted_w)

    # 2. total wealth
    total = sorted_w.sum()

    # 3. weighted sum with 1-indexed ranks: sum of i * w_i
    i = np.arange(1, n + 1)
    weighted_sum = np.sum(i * sorted_w)

    # 4. apply the Gini formula
    return 2 * weighted_sum / (n * total) - (n + 1) / n


def compute_top10_share(w):
    """Share of all wealth held by the ten richest agents."""
    # 1. sort wealth in descending order (richest first)
    sorted_desc = np.sort(w)[::-1]

    # 2. wealth of the ten richest agents
    top10_wealth = sorted_desc[:10].sum()

    # 3-4. divide by total wealth across all agents
    return top10_wealth / w.sum()


# ---------------------------------------------------------------------------
# section 4. the rule of one round (Step 1)
# ---------------------------------------------------------------------------

def one_round(w, rng, f=F):
    """
    Play one round of the yard-sale model and return the new wealth vector.

    Draw a random pairing of all agents. For each pair (a, b) the stake is
    f * min(w_a, w_b); a fair coin decides the winner, whose wealth rises
    by the stake while the loser's falls by it. The same stake leaves one
    pocket and enters the other, so total wealth is unchanged.
    """
    w = w.copy()                               # do not modify the caller's vector

    # random pairing: shuffle the agents, then pair 1st-2nd, 3rd-4th, ...
    order = rng.permutation(len(w))
    a = order[0::2]                            # first member of each pair
    b = order[1::2]                            # second member of each pair

    # the stake is a fraction of the poorer partner's wealth
    stake = f * np.minimum(w[a], w[b])

    # fair coin for each pair: +stake if a wins, -stake if b wins
    a_wins = rng.random(len(a)) < 0.5
    transfer = np.where(a_wins, stake, -stake)

    # move the stake from loser to winner
    w[a] += transfer
    w[b] -= transfer
    return w


# ---------------------------------------------------------------------------
# section 5. one economy over time (Step 2)
# ---------------------------------------------------------------------------

def simulate_economy(rng, rounds=ROUNDS_LONG, n=N, w0=W0, f=F,
                     record_every=RECORD_EVERY, snapshot_rounds=SNAPSHOT_ROUNDS,
                     tau=0.0, tax_fn=None):
    """
    Run one economy for `rounds` rounds. Each round starts from the last
    round's wealth -- the path is the object -- so the loop runs in order.

    tau is the flat wealth tax of Step 4: after each round of trading every
    agent pays tau of their wealth into a pot that is split equally,
        w = (1 - tau) * w + tau * mean(w).
    The default tau = 0 is the untaxed economy of Steps 2 and 3.

    tax_fn is the general tax of Step 5: a function that takes the wealth
    vector and returns each agent's tax rate. After each round every agent
    pays rate_i * w_i into a pot that is split equally. When tax_fn is given,
    the path also records, every round, the gross amount collected and the
    net amount shifted from net payers to net receivers.

    Returns:
      path      : dict of arrays -- the rounds recorded and the Gini and
                  top-10 share at each (every `record_every` rounds, plus 0)
      snapshots : dict {round: copy of the wealth vector at that round}
      w         : the final wealth vector
    """
    w = np.full(n, w0)                         # everyone starts with w0

    # record round 0 (perfect equality) before any trading
    path = {"round": [0], "gini": [compute_gini(w)],
            "top10": [compute_top10_share(w)]}
    snapshots = {0: w.copy()} if 0 in snapshot_rounds else {}
    collected, shifted = [], []                # Step 5 records, one per round

    for t in range(1, rounds + 1):
        # 1. trade among all agents, drawing from the one rng passed in
        w = one_round(w, rng, f)

        # 1b. Step 4 wealth tax: everyone pays tau of their wealth into a pot
        # that is shared equally; total wealth is unchanged
        if tau > 0:
            w = (1 - tau) * w + tau * w.mean()

        # 1c. Step 5 general tax: each agent pays their own rate, the pot is
        # split equally; total wealth is unchanged
        if tax_fn is not None:
            tax = tax_fn(w) * w                # what each agent pays
            share = tax.sum() / n              # what each agent gets back
            net = tax - share                  # > 0: net payer, < 0: net receiver
            collected.append(tax.sum())
            shifted.append(net[net > 0].sum())
            w = w - tax + share

        # 2. periodically record the inequality path
        if t % record_every == 0:
            path["round"].append(t)
            path["gini"].append(compute_gini(w))
            path["top10"].append(compute_top10_share(w))

        # 3. keep the full distribution at the snapshot rounds
        if t in snapshot_rounds:
            snapshots[t] = w.copy()

    # convert lists to arrays for plotting and lookups
    path = {key: np.array(val) for key, val in path.items()}
    if tax_fn is not None:
        path["collected"] = np.array(collected)
        path["shifted"] = np.array(shifted)
    return path, snapshots, w


def plot_inequality_path(path, filename="step2_inequality_path.png"):
    """Plot the Gini and the top-10 share against rounds, side by side."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))

    # left: Gini against rounds, with the Step 0 prediction for reference
    ax1.plot(path["round"], path["gini"], color="tab:blue")
    ax1.axhline(PRED_GINI, color="gray", linestyle=":",
                label=f"Prediction ({PRED_GINI})")
    ax1.set_title("Gini coefficient over time")
    ax1.set_xlabel("Round")
    ax1.set_ylabel("Gini")
    ax1.set_ylim(0, 1)
    ax1.legend(loc="lower right")
    ax1.grid(alpha=0.3)

    # right: top-10 share against rounds, with the Step 0 prediction
    ax2.plot(path["round"], path["top10"], color="tab:red")
    ax2.axhline(PRED_TOP10, color="gray", linestyle=":",
                label=f"Prediction ({PRED_TOP10})")
    ax2.set_title("Share of wealth held by the ten richest")
    ax2.set_xlabel("Round")
    ax2.set_ylabel("Top-10 share")
    ax2.set_ylim(0, 1)
    ax2.legend(loc="lower right")
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def plot_wealth_histograms(snapshots, filename="step2_wealth_histograms.png"):
    """
    Four histograms of the wealth distribution, one per snapshot round, on a
    log wealth axis, with dashed lines at the mean and the median.
    """
    # shared log-spaced bins across all four panels so they are comparable;
    # wealth is always positive (a loser never gives up more than 10% of
    # their own wealth), so the log of the minimum is defined
    all_w = np.concatenate(list(snapshots.values()))
    bins = np.logspace(np.log10(all_w.min()), np.log10(all_w.max()), 26)  # 25 bins

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, (t, w) in zip(axes.flat, sorted(snapshots.items())):
        mean, median = w.mean(), np.median(w)

        ax.hist(w, bins=bins, color="tab:blue", alpha=0.7, edgecolor="white")
        ax.axvline(mean, color="black", linestyle="--",
                   label=f"Mean = {mean:.1f}")
        ax.axvline(median, color="tab:red", linestyle="--",
                   label=f"Median = {median:.3g}")

        ax.set_xscale("log")
        ax.set_title(f"Round {t:,}   (Gini = {compute_gini(w):.3f})")
        ax.set_xlabel("Wealth (log scale)")
        ax.set_ylabel("Number of agents")
        ax.legend(loc="upper left")
        ax.grid(alpha=0.3)

    fig.suptitle("Wealth distribution of one economy over time")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 6. many economies (Step 3)
# ---------------------------------------------------------------------------

# Speed: every economy from Step 3 on is independent and has its own seed,
# so they can run at the same time on separate CPU cores. Each economy still
# uses exactly the same seed and code, so the results are identical to
# running them one after another -- only faster.
_POOL = None    # set in the run section to a pool of worker processes;
                # None means run serially (e.g. when this file is imported)


def pmap(func, items):
    """
    Apply func to every item: across all CPU cores when the worker pool is
    open, otherwise one by one. Results come back in the same order as
    items either way.
    """
    if _POOL is None:
        return [func(item) for item in items]
    return list(_POOL.map(func, items))


def _final_wealth(seed, rounds):
    """Worker: run one untaxed economy from its seed; return final wealth."""
    rng = np.random.default_rng(seed)          # this economy's own stream
    _, _, w = simulate_economy(rng, rounds=rounds, snapshot_rounds=[])
    return w


def run_many_economies(seeds, rounds=ROUNDS_REPLICATE):
    """
    Part A outer loop: run one economy per seed for `rounds` rounds.

    Each economy gets its own generator built from its own seed, so the
    economies are independent. The seeds themselves are made once, before
    this loop, from the single master SEED.

    Returns the final Gini of each economy (shape R) and the final wealth
    vectors stacked into a matrix (shape R x N).
    """
    # one economy per seed, run in parallel across CPU cores
    wealths = pmap(partial(_final_wealth, rounds=rounds), seeds)
    ginis = [compute_gini(w) for w in wealths]
    return np.array(ginis), np.vstack(wealths)


def mean_se_ci(x, level=0.95):
    """
    Sample mean, standard error and confidence interval of x.
    SE = s / sqrt(R); the interval is mean +/- t * SE with R - 1 degrees of
    freedom (t = 2.045 for R = 30, slightly wider than z = 1.96).
    """
    r = len(x)
    mean = x.mean()
    se = x.std(ddof=1) / np.sqrt(r)
    t_crit = stats.t.ppf(0.5 + level / 2, df=r - 1)
    return mean, se, mean - t_crit * se, mean + t_crit * se


def rounds_until_top10_half(rng, target=TARGET_TOP10, tol=TOL,
                            max_iter=MAX_ITER, n=N, w0=W0, f=F):
    """
    Part B inner loop: trade until the ten richest hold `target` of all
    wealth, or until `max_iter` rounds have passed.

    Returns (rounds taken, status), where status is "converged" if the
    top-10 share reached target - tol and "max_iter" if the cap was hit.
    """
    w = np.full(n, w0)
    t = 0
    status = "max_iter"                        # assume failure until it converges

    while t < max_iter:
        w = one_round(w, rng, f)
        t += 1
        if compute_top10_share(w) >= target - tol:
            status = "converged"
            break

    return t, status


def _time_to_half(seed):
    """Worker: Part B for one economy from its seed; returns (rounds, status)."""
    return rounds_until_top10_half(np.random.default_rng(seed))


def plot_gini_sampling(ginis, boot_means, mean, se, lo, hi,
                       filename="step3_gini_sampling.png"):
    """
    Left: histogram of the 30 economies' Ginis with the mean and its 95%
    interval. Right: the sampling distribution of the mean Gini (bootstrap
    resamples of the 30 economies) with the normal curve N(mean, SE) that
    the Central Limit Theorem predicts, and the 95% interval shaded.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    # left: the raw Ginis, one per economy
    ax1.hist(ginis, bins=10, color="tab:blue", alpha=0.7, edgecolor="white")
    ax1.axvline(mean, color="black", linestyle="--", label=f"Mean = {mean:.4f}")
    # 95% interval of the mean: dotted lines at its two ends
    ax1.axvline(lo, color="tab:green", linestyle=":", linewidth=2,
                label=f"95% CI of mean [{lo:.4f}, {hi:.4f}]")
    ax1.axvline(hi, color="tab:green", linestyle=":", linewidth=2)
    ax1.set_title(f"Gini after {ROUNDS_REPLICATE:,} rounds, "
                  f"{len(ginis)} economies")
    ax1.set_xlabel("Gini")
    ax1.set_ylabel("Number of economies")
    ax1.legend(loc="upper left")
    ax1.grid(alpha=0.3)

    # right: sampling distribution of the mean, as a density so the
    # normal curve can be drawn on the same scale
    ax2.hist(boot_means, bins=40, density=True, color="tab:blue", alpha=0.6,
             edgecolor="white", label="Resampled means")
    x = np.linspace(boot_means.min(), boot_means.max(), 300)
    ax2.plot(x, stats.norm.pdf(x, mean, se), color="tab:red", linewidth=2,
             label=f"Normal(mean, SE = {se:.4f})")
    ax2.axvline(mean, color="black", linestyle="--", label=f"Mean = {mean:.4f}")
    ax2.axvline(lo, color="tab:green", linestyle=":", linewidth=2, label="95% CI")
    ax2.axvline(hi, color="tab:green", linestyle=":", linewidth=2)
    ax2.set_title("Sampling distribution of the mean Gini (CLT)")
    ax2.set_xlabel("Mean Gini across 30 economies")
    ax2.set_ylabel("Density")
    ax2.legend(loc="upper left", fontsize=8)
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def plot_lln(wealths, rng, filename="step3_lln_convergence.png"):
    """
    Law of Large Numbers: for each economy, draw its agents in random order
    and plot the running average of their wealth against the number of
    agents drawn. The thick line pools all economies' agents in one random
    order. Every line settles on 100 = E[w_i] (the Planning check).
    """
    fig, ax = plt.subplots(figsize=(10, 5.5))

    # one thin line per economy: running mean over agents in random order
    for w in wealths:
        sample = rng.permutation(w)
        running = np.cumsum(sample) / np.arange(1, len(sample) + 1)
        ax.plot(np.arange(1, len(sample) + 1), running, color="tab:blue",
                alpha=0.25, linewidth=0.8)

    # thick line: all R x N agents pooled, in one random order
    pooled = rng.permutation(wealths.ravel())
    running = np.cumsum(pooled) / np.arange(1, len(pooled) + 1)
    ax.plot(np.arange(1, len(pooled) + 1), running, color="black",
            linewidth=2, label=f"All {wealths.size:,} agents pooled")

    ax.axhline(W0, color="tab:red", linestyle="--", label=f"E[w] = {W0:.0f}")
    ax.plot([], [], color="tab:blue", alpha=0.5,
            label=f"One economy ({wealths.shape[0]} lines)")
    ax.set_xscale("log")
    ax.set_title("Law of Large Numbers: running average wealth converges to 100")
    ax.set_xlabel("Number of agents averaged (log scale)")
    ax.set_ylabel("Running average wealth")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def plot_ci_coverage(means, los, his, true_mean,
                     filename="step3_gini_ci_coverage.png"):
    """
    One horizontal 95% interval per sample, with a dot at the sample mean.
    Intervals that contain the true mean are drawn in blue, misses in red.
    """
    captured = (los <= true_mean) & (true_mean <= his)
    fig, ax = plt.subplots(figsize=(10, 7))

    for k in range(len(means)):
        color = "tab:blue" if captured[k] else "tab:red"
        ax.plot([los[k], his[k]], [k + 1, k + 1], color=color, linewidth=2.5)
        ax.plot(means[k], k + 1, "o", color=color, markersize=5)

    ax.axvline(true_mean, color="black", linestyle="--",
               label=f"True mean Gini = {true_mean:.4f}")

    # empty plots only to put the two colours in the legend
    ax.plot([], [], color="tab:blue", linewidth=2.5, label="Captures the true mean")
    ax.plot([], [], color="tab:red", linewidth=2.5, label="Misses the true mean")

    ax.set_title(f"95% confidence intervals for the mean Gini: "
                 f"{captured.sum()} of {len(means)} capture the true mean")
    ax.set_xlabel(f"Mean Gini after {ROUNDS_REPLICATE:,} rounds "
                  f"(each sample = {SAMPLE_SIZE} economies)")
    ax.set_ylabel("Sample")
    ax.set_yticks(range(1, len(means) + 1))
    ax.invert_yaxis()                          # sample 1 at the top
    # legend below the axes so it never covers an interval
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3)
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def plot_time_to_half(times, filename="step3_time_to_half.png"):
    """Histogram of rounds until the ten richest hold half of all wealth."""
    fig, ax = plt.subplots(figsize=(9, 5))

    ax.hist(times, bins=10, color="tab:blue", alpha=0.7, edgecolor="white")
    ax.axvline(np.median(times), color="tab:red", linestyle="--",
               label=f"Median = {np.median(times):,.0f}")
    ax.axvline(times.mean(), color="black", linestyle="--",
               label=f"Mean = {times.mean():,.0f}")
    ax.set_title(f"Rounds until the ten richest hold half of all wealth "
                 f"({len(times)} economies)")
    ax.set_xlabel("Rounds")
    ax.set_ylabel("Number of economies")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 7. a remedy: the wealth tax (Step 4)
# ---------------------------------------------------------------------------

def _tax_economy(job):
    """
    Worker: run one taxed economy. job = (seed, tau, rounds, tax_fn).
    Returns its final Gini and top-10 share, its Gini path, and (with
    tax_fn) its average gross collection and net shift per round.
    """
    seed, tau, rounds, tax_fn = job
    rng = np.random.default_rng(seed)          # this economy's own stream
    path, _, w = simulate_economy(rng, rounds=rounds, snapshot_rounds=[],
                                  tau=tau, tax_fn=tax_fn)
    out = {"gini": compute_gini(w), "top10": compute_top10_share(w),
           "path": path["gini"], "rounds": path["round"]}
    if tax_fn is not None:
        out["collected"] = path["collected"].mean()
        out["shifted"] = path["shifted"].mean()
    return out


def collect_tax_results(outs):
    """
    Stack the per-economy results of _tax_economy into one dict: arrays of
    final Ginis and top-10 shares, the Gini paths (one row per economy),
    and the collection / shift averages when they were recorded.
    """
    res = {"gini": np.array([o["gini"] for o in outs]),
           "top10": np.array([o["top10"] for o in outs]),
           "paths": np.vstack([o["path"] for o in outs]),
           "rounds": outs[0]["rounds"]}
    if "collected" in outs[0]:
        res["collected"] = np.array([o["collected"] for o in outs])
        res["shifted"] = np.array([o["shifted"] for o in outs])
    return res


def run_tax_economies(seeds, tau=0.0, rounds=ROUNDS_TAX, tax_fn=None):
    """
    Run one taxed economy per seed for `rounds` rounds, with either the flat
    tax tau (Step 4) or a general tax function tax_fn (Step 5).

    Returns a dict with each economy's final Gini and top-10 share, and the
    Gini path of every economy (one row per economy, recorded every
    RECORD_EVERY rounds) for the convergence plot. With tax_fn it also
    returns each economy's average gross collection and net shift per round.
    """
    # one economy per seed, run in parallel across CPU cores
    jobs = [(seed, tau, rounds, tax_fn) for seed in seeds]
    return collect_tax_results(pmap(_tax_economy, jobs))


def progressive_rates(w):
    """
    Step 5 tax rate for each agent from their current wealth bracket:
    0% below 100, 1% from 100 up to 200, 3% from 200 up.
    """
    # np.digitize gives 0, 1 or 2: the number of bracket edges at or below w
    return np.array(BRACKET_RATES)[np.digitize(w, BRACKET_EDGES)]


def flat_rates(w, tau):
    """Everyone's tax rate under a flat tax: tau for every agent."""
    return np.full(len(w), tau)


def flat_rate(tau):
    """
    A flat tax written as a tax function, so it records the same amounts.
    (A partial of a named function, not a lambda, so worker processes can
    receive it.)
    """
    return partial(flat_rates, tau=tau)


def welch_test(a, b, level=0.95):
    """
    Welch two-sample t-test of mean(a) = mean(b), for two independent groups
    that need not have equal variances.

    Returns a dict with the difference in means a - b, its standard error,
    the Welch-Satterthwaite degrees of freedom, the 95% interval, the t
    statistic and the two-sided p-value.
    """
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    t_crit = stats.t.ppf(0.5 + level / 2, df)
    d = a.mean() - b.mean()

    # scipy's Welch test gives the same t; it is used here for the p-value
    test = stats.ttest_ind(a, b, equal_var=False)
    return {"diff": d, "se": se, "df": df, "lo": d - t_crit * se,
            "hi": d + t_crit * se, "t": test.statistic, "p": test.pvalue}


def plot_differences(prog, match, tests, rng,
                     filename="step5_difference_histograms.png"):
    """
    Histograms of the difference in means (progressive - matched flat) for
    the Gini and the top-10 share. Each is drawn by resampling both groups
    of 30 economies with replacement and taking the difference of their
    means, with the normal curve N(diff, SE) and the 95% interval. Zero (no
    difference) lies far off the axis, so a note gives its distance in SEs.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    panels = [("gini", "Gini", "mean Gini", 1.0, ".4f"),
              ("top10", "Top-10 share", "mean top-10 share (percentage points)",
               100.0, ".2f")]

    for ax, (key, name, xname, scale, fmt) in zip(axes, panels):
        a, b = prog[key], match[key]
        res = tests[key]

        # resampled differences in means, in display units
        boot = (rng.choice(a, size=(NUM_BOOTSTRAP, len(a))).mean(axis=1)
                - rng.choice(b, size=(NUM_BOOTSTRAP, len(b))).mean(axis=1)) * scale
        d, se = res["diff"] * scale, res["se"] * scale
        lo, hi = res["lo"] * scale, res["hi"] * scale

        ax.hist(boot, bins=20, density=True, color="tab:blue", alpha=0.6,
                edgecolor="white", label="Resampled differences")
        x = np.linspace(boot.min(), boot.max(), 400)
        ax.plot(x, stats.norm.pdf(x, d, se), color="tab:red", linewidth=2,
                label="Normal(difference, SE)")
        ax.axvline(d, color="black", linestyle="--",
                   label=f"Difference = {d:{fmt}}")
        ax.axvline(lo, color="tab:green", linestyle=":", linewidth=2,
                   label=f"95% CI [{lo:{fmt}}, {hi:{fmt}}]")
        ax.axvline(hi, color="tab:green", linestyle=":", linewidth=2)

        # zero is |t| standard errors away -- far off the right of the axis
        ax.annotate(f"0 (no difference) is {abs(res['t']):.0f} SEs\n"
                    f"to the right, off the chart  →",
                    xy=(0.98, 0.5), xycoords="axes fraction", ha="right",
                    fontsize=9, color="tab:gray")

        ax.set_title(f"{name}: progressive − matched flat\n"
                     f"Welch t = {res['t']:.1f}, df = {res['df']:.1f}, "
                     f"p = {res['p']:.2e}", fontsize=11)
        ax.set_xlabel(f"Difference in {xname}")
        ax.set_ylabel("Density")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(alpha=0.3)

    fig.suptitle("Is the progressive tax's advantage real? "
                 "Differences in means with Welch t-tests")
    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def first_crossing(taus, values, target=GINI_TARGET):
    """
    Smallest tau at which `values` falls below `target`, found by linear
    interpolation between the two grid points either side of the crossing.
    Returns None if `values` never falls below the target on the grid.
    """
    for k in range(1, len(taus)):
        if values[k - 1] >= target > values[k]:
            # straight line between (tau_{k-1}, v_{k-1}) and (tau_k, v_k)
            frac = (values[k - 1] - target) / (values[k - 1] - values[k])
            return taus[k - 1] + frac * (taus[k] - taus[k - 1])
    if values[0] < target:
        return taus[0]
    return None


def plot_tax_sampling(series, rng, filename, suptitle, nrows, ncols):
    """
    One panel per tax policy: the sampling distribution of the mean Gini
    (bootstrap resamples of the 30 economies) with the normal curve
    N(mean, SE), the mean, and dotted lines at the ends of the 95% interval.

    series is a list of (label, results) pairs; the last panel of the
    nrows x ncols grid holds the legend, so the grid needs one spare panel.
    """
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.5 * ncols, 4.25 * nrows))

    for ax, (label, res) in zip(axes.flat, series):
        ginis = res["gini"]
        mean, se, lo, hi = mean_se_ci(ginis)

        # resample the 30 economies with replacement, take the mean each time
        boot = rng.choice(ginis, size=(NUM_BOOTSTRAP, len(ginis))).mean(axis=1)

        ax.hist(boot, bins=20, density=True, color="tab:blue", alpha=0.6,
                edgecolor="white")
        x = np.linspace(boot.min(), boot.max(), 300)
        ax.plot(x, stats.norm.pdf(x, mean, se), color="tab:red", linewidth=2)
        ax.axvline(mean, color="black", linestyle="--")
        # 95% interval of the mean: dotted lines at its two ends
        ax.axvline(lo, color="tab:green", linestyle=":", linewidth=2)
        ax.axvline(hi, color="tab:green", linestyle=":", linewidth=2)

        ax.set_title(f"{label}\nmean Gini = {mean:.4f}, "
                     f"95% CI [{lo:.4f}, {hi:.4f}]", fontsize=10)
        ax.set_xlabel("Mean Gini across 30 economies")
        ax.set_ylabel("Density")
        ax.tick_params(axis="x", labelsize=8)
        ax.grid(alpha=0.3)

    # hide any unused panels; the last one holds the legend instead of a plot
    for ax in list(axes.flat)[len(series):]:
        ax.axis("off")
    legend_ax = axes.flat[-1]
    legend_ax.axis("off")
    legend_ax.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, color="tab:blue", alpha=0.6),
                 plt.Line2D([], [], color="tab:red", linewidth=2),
                 plt.Line2D([], [], color="black", linestyle="--"),
                 plt.Line2D([], [], color="tab:green", linestyle=":", linewidth=2)],
        labels=["Resampled means", "Normal(mean, SE)", "Mean", "95% CI"],
        loc="center", fontsize=12)

    fig.suptitle(suptitle)
    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def plot_tax_convergence(series, filename, title, colors=None):
    """
    Convergence plot: the Gini over time for each tax policy, averaged across
    the 30 economies, with a shaded 95% interval at each recorded round.
    With a tax the Gini levels off at a steady value; without one it keeps
    climbing. series is a list of (label, results) pairs.
    """
    fig, ax = plt.subplots(figsize=(11, 6))
    if colors is None:
        colors = plt.cm.viridis(np.linspace(0, 0.9, len(series)))

    for (label, res), color in zip(series, colors):
        paths = res["paths"]                   # economies x recorded rounds
        rounds = res["rounds"]
        mean = paths.mean(axis=0)
        t_crit = stats.t.ppf(0.975, df=paths.shape[0] - 1)
        half = t_crit * paths.std(axis=0, ddof=1) / np.sqrt(paths.shape[0])

        ax.plot(rounds, mean, color=color, linewidth=2, label=label)
        ax.fill_between(rounds, mean - half, mean + half, color=color, alpha=0.25)

    ax.axhline(GINI_TARGET, color="tab:red", linestyle="--",
               label=f"Gini = {GINI_TARGET}")
    ax.set_title(title)
    ax.set_xlabel("Round")
    ax.set_ylabel("Gini")
    ax.set_ylim(0, 1)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


def plot_gini_vs_tax(taus, means, los, his, tau_star, tau_lo, tau_hi,
                     filename="step4_gini_vs_tax.png"):
    """
    Mean Gini (with 95% interval error bars) against the tax rate, the
    Gini = 0.5 line, the estimated threshold tau*, and the range of tau over
    which the interval band crosses 0.5.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    taus = np.array(taus)

    # mean Gini with its 95% interval at each tax rate
    ax.errorbar(taus, means, yerr=[means - los, his - means], fmt="o-",
                color="tab:blue", capsize=4, label="Mean Gini (95% CI)")
    ax.fill_between(taus, los, his, color="tab:blue", alpha=0.15)

    ax.axhline(GINI_TARGET, color="tab:red", linestyle="--",
               label=f"Gini = {GINI_TARGET}")

    # the threshold and its uncertainty range
    if tau_star is not None:
        ax.axvline(tau_star, color="black", linestyle=":",
                   label=f"Threshold τ* ≈ {tau_star:.4f}")
        ax.plot(tau_star, GINI_TARGET, "k*", markersize=14)
    if tau_lo is not None and tau_hi is not None:
        ax.axvspan(tau_lo, tau_hi, color="tab:orange", alpha=0.3,
                   label=f"Threshold range [{tau_lo:.4f}, {tau_hi:.4f}]")

    # symlog spreads out the small tax rates while still showing tau = 0
    ax.set_xscale("symlog", linthresh=0.001)
    ax.set_xticks(taus)
    ax.set_xticklabels([f"{t:g}" for t in taus])
    ax.set_title(f"Mean Gini after {ROUNDS_TAX:,} rounds against the wealth tax rate")
    ax.set_xlabel("Wealth tax rate τ (log scale above 0.001)")
    ax.set_ylabel("Gini")
    ax.set_ylim(0, 1)
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join("figures", filename), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# section 8. printing helpers
# ---------------------------------------------------------------------------

def print_header(title):
    """Print a section title between two rules so each step stands apart."""
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def sci(x):
    """Write a number as 'a.bcd x 10^k', e.g. 1.645 x 10^-20."""
    k = int(np.floor(np.log10(x)))
    return f"{x / 10**k:.3f} x 10^{k}"


# ---------------------------------------------------------------------------
# section 9. run: checks, one round, one economy, many economies, the tax
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # open one pool of worker processes, one per CPU core, for the many-
    # economy steps; works on any machine (1 core simply runs one at a time)
    _POOL = ProcessPoolExecutor(max_workers=os.cpu_count())

    # --- Setup check: Gini and top-10 share on vectors with known answers ---
    equal = np.full(N, W0)                     # everyone equal
    one_has_all = np.zeros(N)                  # one agent holds everything
    one_has_all[-1] = N * W0

    # everyone equal -> Gini 0 and the top 10 hold exactly 10/N of the wealth
    assert np.isclose(compute_gini(equal), 0.0)
    assert np.isclose(compute_top10_share(equal), 10 / N)
    # one has all -> Gini (n - 1)/n, which is 1 as n grows (0.999 at n = 1,000),
    # and the top 10 hold everything
    assert np.isclose(compute_gini(one_has_all), (N - 1) / N)
    assert np.isclose(compute_top10_share(one_has_all), 1.0)

    print_header("SETUP CHECK: do the inequality measures give known answers?")
    print(f"  {'Test economy (1,000 agents)':<30}{'Gini':>8}{'Expected':>10}"
          f"{'Top-10 share':>15}{'Expected':>10}")
    print(f"  {'Everyone has 100':<30}{compute_gini(equal):>8.3f}{'0':>10}"
          f"{compute_top10_share(equal):>15.1%}{'1%':>10}")
    print(f"  {'One agent has everything':<30}{compute_gini(one_has_all):>8.3f}"
          f"{'~1':>10}{compute_top10_share(one_has_all):>15.1%}{'100%':>10}")
    print("  PASSED (with 1,000 agents the maximum Gini is 999/1000 = 0.999)")

    # --- Step 1: one round on a four-agent economy -------------------------
    # seed ONCE, outside any loop, so each later draw continues the same
    # stream instead of restarting at its first number
    rng = np.random.default_rng(SEED)

    w_small = np.full(4, W0)                   # four agents with 100 each
    w_after = one_round(w_small, rng)

    # total wealth must not change
    assert np.isclose(w_after.sum(), w_small.sum()), "total wealth changed"

    print_header("STEP 1: one round of trading with 4 agents")
    print(f"  {'Agent':<16}" + "".join(f"{i:>8}" for i in range(4)) + f"{'Total':>10}")
    print(f"  {'Before':<16}" + "".join(f"{x:>8.0f}" for x in w_small)
          + f"{w_small.sum():>10.0f}")
    print(f"  {'After':<16}" + "".join(f"{x:>8.0f}" for x in w_after)
          + f"{w_after.sum():>10.0f}")
    print("  PASSED: total wealth did not change")

    # --- Step 2: one economy over 20,000 rounds ----------------------------
    # reuse the same rng (seeded once above) -- no re-seeding here
    path, snapshots, w_end = simulate_economy(rng)

    plot_inequality_path(path)
    plot_wealth_histograms(snapshots)

    # total wealth is still conserved after 20,000 rounds
    assert np.isclose(w_end.sum(), N * W0), "total wealth was not conserved"

    def at_round(key, t):
        """Look up a recorded path statistic at round t."""
        return path[key][path["round"] == t][0]

    print_header(f"STEP 2: one economy of {N:,} agents over {ROUNDS_LONG:,} rounds")

    # Gini at the report rounds (all are multiples of RECORD_EVERY)
    print("  Inequality over time (Gini: 0 = equal, 1 = one person has it all)")
    print(f"  {'Round':>10}{'Gini':>10}{'Top-10 share':>16}")
    for t in REPORT_ROUNDS:
        print(f"  {t:>10,}{at_round('gini', t):>10.3f}{at_round('top10', t):>16.1%}")

    # end-of-run statistics
    richest_share = w_end.max() / w_end.sum()
    median_wealth = np.median(w_end)
    share_poor = np.mean(w_end < POOR_LINE)
    print(f"\n  At the end (round {ROUNDS_LONG:,}), everyone having started with {W0:.0f}:")
    print(f"    {'Richest agent holds':<32}{richest_share:.1%} of all wealth "
          f"({w_end.max():,.0f} units)")
    print(f"    {'Median agent has':<32}{sci(median_wealth)} units")
    print(f"    {f'Agents with less than {POOR_LINE:g} unit':<32}{share_poor:.1%}")
    print(f"    {'Total wealth':<32}{w_end.sum():,.0f} units "
          f"(started at {N * W0:,.0f}) -- PASSED, conserved")

    # comparison with the Step 0 prediction (made for 10,000 rounds)
    print(f"\n  Step 0 prediction vs. simulation")
    print(f"  {'':<16}{'Predicted':>12}{f'Round {ROUNDS:,}':>16}{f'Round {ROUNDS_LONG:,}':>16}")
    print(f"  {'Gini':<16}{PRED_GINI:>12.2f}{at_round('gini', ROUNDS):>16.3f}"
          f"{at_round('gini', ROUNDS_LONG):>16.3f}")
    print(f"  {'Top-10 share':<16}{PRED_TOP10:>12.0%}{at_round('top10', ROUNDS):>16.1%}"
          f"{at_round('top10', ROUNDS_LONG):>16.1%}")

    print("\n  Plots saved: step2_inequality_path.png, step2_wealth_histograms.png")

    # --- Step 3: many economies --------------------------------------------
    # all seeds come from the master SEED, made ONCE here before any loop:
    # Part A's economies, Part B's economies, and one stream for resampling
    # and plotting. Each child seed gives an independent stream.
    master = np.random.SeedSequence(SEED)
    child_seeds = master.spawn(2 * NUM_ECONOMIES + 1)
    seeds_a = child_seeds[:NUM_ECONOMIES]                   # Part A economies
    seeds_b = child_seeds[NUM_ECONOMIES:2 * NUM_ECONOMIES]  # Part B economies
    rng_misc = np.random.default_rng(child_seeds[-1])       # resampling / plots
    # a second spawn continues where the first stopped, so these seeds are
    # new and do not overlap with Part A's or Part B's
    seeds_cov = master.spawn(NUM_SAMPLES * SAMPLE_SIZE)     # CI coverage economies

    # Part A: 30 economies x 5,000 rounds
    ginis, wealths = run_many_economies(seeds_a)
    mean_g, se_g, lo_g, hi_g = mean_se_ci(ginis)

    # sampling distribution of the mean Gini: resample the 30 economies with
    # replacement and take the mean each time
    boot_means = rng_misc.choice(ginis, size=(NUM_BOOTSTRAP, len(ginis))).mean(axis=1)

    plot_gini_sampling(ginis, boot_means, mean_g, se_g, lo_g, hi_g)
    plot_lln(wealths, rng_misc)

    # the Planning check: every economy's mean wealth is exactly w0
    assert np.allclose(wealths.mean(axis=1), W0), "mean wealth drifted from w0"

    print_header(f"STEP 3A: {NUM_ECONOMIES} independent economies, "
                 f"{ROUNDS_REPLICATE:,} rounds each")
    print(f"  {'Mean Gini':<28}{mean_g:.4f}")
    print(f"  {'Standard error':<28}{se_g:.4f}")
    print(f"  {'95% interval for the mean':<28}[{lo_g:.4f}, {hi_g:.4f}]")
    print(f"  {'Lowest / highest Gini':<28}{ginis.min():.4f} / {ginis.max():.4f}")
    print(f"  {'Mean wealth per economy':<28}{W0:.0f} in all {NUM_ECONOMIES} "
          f"-- PASSED, E[w] = 100")
    print("\n  Plots saved: step3_gini_sampling.png, step3_lln_convergence.png")

    # CI coverage: 20 separate samples of 10 economies, one 95% CI each.
    # The "true" mean is estimated by the grand mean of all 200 economies.
    ginis_cov, _ = run_many_economies(seeds_cov)
    samples = ginis_cov.reshape(NUM_SAMPLES, SAMPLE_SIZE)  # one row per sample
    true_mean = ginis_cov.mean()

    cis = np.array([mean_se_ci(s) for s in samples])       # mean, se, lo, hi
    means_s, los_s, his_s = cis[:, 0], cis[:, 2], cis[:, 3]
    captured = (los_s <= true_mean) & (true_mean <= his_s)
    plot_ci_coverage(means_s, los_s, his_s, true_mean)

    print_header(f"STEP 3A (cont.): do the 95% intervals capture the true mean?")
    print(f"  {NUM_SAMPLES} samples of {SAMPLE_SIZE} economies each "
          f"({NUM_SAMPLES * SAMPLE_SIZE} new economies, {ROUNDS_REPLICATE:,} rounds)")
    print(f"  True mean Gini (grand mean of all {ginis_cov.size}): {true_mean:.4f}\n")
    print(f"  {'Sample':>8}{'Mean Gini':>12}{'95% interval':>24}{'Captures?':>12}")
    for k in range(NUM_SAMPLES):
        print(f"  {k + 1:>8}{means_s[k]:>12.4f}"
              f"{f'[{los_s[k]:.4f}, {his_s[k]:.4f}]':>24}"
              f"{'yes' if captured[k] else 'NO':>12}")
    print(f"\n  {captured.sum()} of {NUM_SAMPLES} intervals capture the true mean "
          f"({captured.mean():.0%}; about 95% expected)")
    print("\n  Plot saved: step3_gini_ci_coverage.png")

    # Part B: 30 more economies, each run until the top 10 hold half, in
    # parallel across CPU cores (each from its own seed)
    outs = pmap(_time_to_half, seeds_b)
    times = np.array([t for t, _ in outs])
    statuses = np.array([status for _, status in outs])
    converged = statuses == "converged"

    print_header(f"STEP 3B: rounds until the ten richest hold "
                 f"{TARGET_TOP10:.0%} of all wealth")
    print(f"  {NUM_ECONOMIES} economies, cap {MAX_ITER:,} rounds, tolerance {TOL:g}")
    print(f"  {'Converged':<28}{converged.sum()} of {NUM_ECONOMIES}")
    print(f"  {'Hit the cap':<28}{(~converged).sum()} of {NUM_ECONOMIES}")

    if converged.any():
        t_conv = times[converged]
        plot_time_to_half(t_conv)
        print(f"\n  {'Median':<28}{np.median(t_conv):,.0f} rounds")
        print(f"  {'Minimum':<28}{t_conv.min():,} rounds")
        print(f"  {'Maximum':<28}{t_conv.max():,} rounds")
        print(f"  {'Mean':<28}{t_conv.mean():,.0f} rounds")
        print("\n  Plot saved: step3_time_to_half.png")

    # --- Step 4: a remedy -- the flat wealth tax ---------------------------
    # 30 new seeds per tax rate, spawned from the same master after all of
    # Step 3's, so Step 3's results are unchanged
    seeds_tax = master.spawn(len(TAUS) * NUM_ECONOMIES)

    # all 7 x 30 = 210 economies go to the workers at once, so no core sits
    # idle between tax rates; then the results are split back by rate
    jobs = [(seeds_tax[k * NUM_ECONOMIES + j], tau, ROUNDS_TAX, None)
            for k, tau in enumerate(TAUS) for j in range(NUM_ECONOMIES)]
    outs = pmap(_tax_economy, jobs)
    results = {}
    for k, tau in enumerate(TAUS):
        results[tau] = collect_tax_results(
            outs[k * NUM_ECONOMIES:(k + 1) * NUM_ECONOMIES])

    # mean Gini, SE and 95% interval, and mean top-10 share, at each tau
    gini_stats = np.array([mean_se_ci(results[tau]["gini"]) for tau in TAUS])
    top10_stats = np.array([mean_se_ci(results[tau]["top10"]) for tau in TAUS])
    means_t, los_t, his_t = gini_stats[:, 0], gini_stats[:, 2], gini_stats[:, 3]

    # the threshold: where the mean Gini crosses 0.5, and where the lower and
    # upper ends of the interval cross it (the range of plausible thresholds)
    tau_star = first_crossing(TAUS, means_t)
    tau_lo = first_crossing(TAUS, los_t)      # optimistic end
    tau_hi = first_crossing(TAUS, his_t)      # cautious end

    # smallest tau on the grid whose mean Gini, and whose whole interval,
    # are below 0.5
    below_mean = [tau for tau, m in zip(TAUS, means_t) if m < GINI_TARGET]
    below_ci = [tau for tau, h in zip(TAUS, his_t) if h < GINI_TARGET]

    tax_series = [(f"τ = {tau}", results[tau]) for tau in TAUS]
    plot_tax_sampling(tax_series, rng_misc, "step4_tax_sampling.png",
                      f"Sampling distribution of the mean Gini after "
                      f"{ROUNDS_TAX:,} rounds, by wealth tax rate τ",
                      nrows=2, ncols=4)
    plot_tax_convergence(tax_series, "step4_gini_convergence.png",
                         "Gini over time by wealth tax rate "
                         "(mean of 30 economies, 95% band)")
    plot_gini_vs_tax(TAUS, means_t, los_t, his_t, tau_star, tau_lo, tau_hi)

    print_header(f"STEP 4: a flat wealth tax, {NUM_ECONOMIES} economies x "
                 f"{ROUNDS_TAX:,} rounds per rate")
    print(f"  {'Tax rate τ':>10}{'Mean Gini':>12}{'SE':>9}{'95% interval':>22}"
          f"{'Top-10 share':>15}{'Gini < 0.5?':>14}")
    for k, tau in enumerate(TAUS):
        if his_t[k] < GINI_TARGET:
            verdict = "yes"
        elif los_t[k] < GINI_TARGET:
            verdict = "unclear"                # interval straddles 0.5
        else:
            verdict = "no"
        print(f"  {tau:>10g}{means_t[k]:>12.4f}{gini_stats[k, 1]:>9.4f}"
              f"{f'[{los_t[k]:.4f}, {his_t[k]:.4f}]':>22}"
              f"{top10_stats[k, 0]:>15.1%}{verdict:>14}")

    w_lab = 50                                 # label width so values line up
    print(f"\n  {f'Smallest τ on the grid with mean Gini < {GINI_TARGET}':<{w_lab}}"
          f"{below_mean[0] if below_mean else 'none'}")
    print(f"  {f'Smallest τ on the grid with the whole CI < {GINI_TARGET}':<{w_lab}}"
          f"{below_ci[0] if below_ci else 'none'}")
    if tau_star is not None:
        print(f"  {f'Interpolated threshold τ* (mean Gini = {GINI_TARGET})':<{w_lab}}"
              f"{tau_star:.4f}")
    if tau_lo is not None and tau_hi is not None:
        print(f"  {'Range from the 95% interval band':<{w_lab}}"
              f"[{tau_lo:.4f}, {tau_hi:.4f}]")
    print("\n  Plots saved: step4_tax_sampling.png, step4_gini_convergence.png,"
          " step4_gini_vs_tax.png")

    # --- Step 5: a remedy of our own -- the progressive tax ----------------
    # new seeds again, spawned after all of Step 4's
    seeds_prog = master.spawn(NUM_ECONOMIES)
    seeds_match = master.spawn(NUM_ECONOMIES)
    w_total = N * W0                           # total wealth, fixed at 100,000

    # 1. the progressive tax: 30 economies x 10,000 rounds
    prog = run_tax_economies(seeds_prog, rounds=ROUNDS_PROG,
                             tax_fn=progressive_rates)

    # 2. its effective (flat-equivalent) rate: average dollars collected per
    # round as a fraction of total wealth, one value per economy
    eff_rate = mean_se_ci(prog["collected"] / w_total)
    net_rate = mean_se_ci(prog["shifted"] / w_total)
    tau_match = eff_rate[0]

    # 3. a flat tax at that matched rate, on 30 fresh economies, written as a
    # tax function so it records the same collected / shifted amounts
    match = run_tax_economies(seeds_match, rounds=ROUNDS_PROG,
                              tax_fn=flat_rate(tau_match))
    net_rate_match = mean_se_ci(match["shifted"] / w_total)

    # 4. plots: sampling distributions and Gini over time
    match_label = f"Flat tax at matched τ = {tau_match:.4f}"
    step5_series = [("Progressive tax (0% / 1% / 3%)", prog), (match_label, match)]
    plot_tax_sampling(step5_series, rng_misc, "step5_tax_sampling.png",
                      f"Sampling distribution of the mean Gini after "
                      f"{ROUNDS_PROG:,} rounds: progressive vs matched flat tax",
                      nrows=1, ncols=3)
    plot_tax_convergence([("No tax (Step 4, τ = 0)", results[0])] + step5_series,
                         "step5_gini_convergence.png",
                         "Gini over time: progressive vs matched flat tax "
                         "(mean of 30 economies, 95% band)",
                         colors=["tab:gray", "tab:purple", "tab:orange"])

    # 5. are the differences statistically significant? Welch t-tests of
    # progressive vs matched flat, and histograms of the differences
    tests = {key: welch_test(prog[key], match[key]) for key in ("gini", "top10")}
    plot_differences(prog, match, tests, rng_misc)

    print_header(f"STEP 5: a progressive tax, {NUM_ECONOMIES} economies x "
                 f"{ROUNDS_PROG:,} rounds")
    print("  Brackets (whole wealth taxed at the bracket's rate, pot split equally):")
    print("    w < 100: 0%    100 <= w < 200: 1%    w >= 200: 3%\n")

    # how much the progressive tax moves, per round, as a share of all wealth
    print("  Redistribution per round (mean of 30 economies, 95% interval)")
    print(f"    {'Gross collected (effective rate)':<40}{eff_rate[0]:.4%}  "
          f"[{eff_rate[2]:.4%}, {eff_rate[3]:.4%}]   "
          f"= {eff_rate[0] * w_total:,.0f} of {w_total:,.0f} units")
    print(f"    {'Net shifted from payers to receivers':<40}{net_rate[0]:.4%}  "
          f"[{net_rate[2]:.4%}, {net_rate[3]:.4%}]   "
          f"= {net_rate[0] * w_total:,.0f} units")
    print(f"    {'Net shifted, matched flat tax':<40}{net_rate_match[0]:.4%}  "
          f"[{net_rate_match[2]:.4%}, {net_rate_match[3]:.4%}]   "
          f"= {net_rate_match[0] * w_total:,.0f} units")
    print(f"  Matched flat tax rate: τ = {tau_match:.4f}\n")

    # the comparison table
    rows = [("No tax (Step 4)", results[0], 0.0, 0.0),
            ("Progressive tax", prog, eff_rate[0], net_rate[0]),
            ("Flat tax, matched τ", match, tau_match, net_rate_match[0])]
    print(f"  {'Policy':<22}{'Collected':>11}{'Net shifted':>13}"
          f"{'Mean Gini [95% CI]':>28}{'Top-10 share [95% CI]':>28}")
    for name, res, coll, net in rows:
        g, _, glo, ghi = mean_se_ci(res["gini"])
        s, _, slo, shi = mean_se_ci(res["top10"])
        print(f"  {name:<22}{coll:>11.3%}{net:>13.3%}"
              f"{f'{g:.4f} [{glo:.4f}, {ghi:.4f}]':>28}"
              f"{f'{s:.2%} [{slo:.2%}, {shi:.2%}]':>28}")

    # is the difference real? progressive minus matched flat
    print("\n  Progressive minus matched flat: Welch two-sample t-tests")
    print("  H0: the two taxes give the same mean; H1: the means differ (two-sided)")
    print(f"  {'Measure':<16}{'Difference':>12}{'95% interval':>26}"
          f"{'t':>9}{'df':>7}{'p-value':>12}   Significant?")
    for key, name, scale, unit in [("gini", "Gini", 1.0, ""),
                                   ("top10", "Top-10 share", 100.0, " pp")]:
        r = tests[key]
        diff = f"{r['diff'] * scale:+.4f}{unit}"
        interval = f"[{r['lo'] * scale:+.4f}, {r['hi'] * scale:+.4f}]{unit}"
        verdict = "yes (p < 0.05)" if r["p"] < 0.05 else "no"
        print(f"  {name:<16}{diff:>12}"
              f"{interval:>26}{r['t']:>9.1f}{r['df']:>7.1f}{r['p']:>12.2e}"
              f"   {verdict}")
    print("\n  Plots saved: step5_tax_sampling.png, step5_gini_convergence.png,"
          " step5_difference_histograms.png")

    # close the worker processes
    _POOL.shutdown()

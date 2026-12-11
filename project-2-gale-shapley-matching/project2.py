"""
Project 2, Option 1: Does it matter who proposes?

Implements the Gale-Shapley deferred acceptance algorithm on the balanced
100-man / 100-woman market in market_balanced_100.json, runs it once with
men proposing and once with women proposing, and measures the proposer
advantage (mean/median rank, statistical significance, individual shifts).

Correctness checks (consistency, completeness, stability, no-harm) live in
project2_verify.py, not here.
"""

# section 1. import packages
import json
import copy
import os
from collections import deque
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt

# set the working directory to the folder where this file is stored
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("figures", exist_ok=True)

# section 2. import the datasets
with open('market_balanced_100.json') as f:
    preference = json.load(f)
del f

# pull the two sides out of the raw dict, deep-copied so nothing downstream
# can accidentally mutate the original loaded json
men_preferences = copy.deepcopy(preference["men_preferences"])
women_preferences = copy.deepcopy(preference["women_preferences"])
del preference


# ---------------------------------------------------------------------------
# section 3. deferred acceptance algorithm (reusable for either side proposing)
# ---------------------------------------------------------------------------

def deferred_acceptance(proposer_prefs, receiver_prefs):
    """
    Run Gale-Shapley deferred acceptance.

    proposer_prefs: {proposer_id: [receiver_id, ...]} ranked best to worst
    receiver_prefs: {receiver_id: [proposer_id, ...]} ranked best to worst

    Returns a dict mapping every proposer to their matched receiver
    (equivalently, every receiver to their matched proposer).
    """
    # Bookkeeping:
    # - proposal_index: how far down their own list each proposer has gotten
    # - receiver_rank: each receiver's preference list turned into a lookup
    #   table (person -> rank) so "who do you prefer" is an O(1) comparison
    # - engaged: current tentative match for both proposers and receivers
    proposal_index = {p: 0 for p in proposer_prefs}
    receiver_rank = {
        r: {person: rank for rank, person in enumerate(prefs)}
        for r, prefs in receiver_prefs.items()
    }
    engaged = {}  # maps both proposer -> receiver and receiver -> proposer
    free_proposers = deque(proposer_prefs.keys())

    while free_proposers:
        proposer = free_proposers.popleft()
        prefs = proposer_prefs[proposer]
        target = prefs[proposal_index[proposer]]
        proposal_index[proposer] += 1

        current_partner = engaged.get(target)
        if current_partner is None:
            # target is free, tentatively match
            engaged[proposer] = target
            engaged[target] = proposer
        elif receiver_rank[target][proposer] < receiver_rank[target][current_partner]:
            # target prefers the new proposer, dump the old partner
            del engaged[current_partner]
            engaged[proposer] = target
            engaged[target] = proposer
            free_proposers.append(current_partner)
        else:
            # target rejects the proposer, who remains free
            free_proposers.append(proposer)

    return engaged


# ---------------------------------------------------------------------------
# section 4. measurement: quantifying proposer advantage
# ---------------------------------------------------------------------------

def ranks_achieved(matching, prefs):
    """For each person in prefs, the rank (0 = best) of the partner they got."""
    return {p: prefs[p].index(matching[p]) for p in prefs}


def summarize_ranks(ranks):
    """Summarize {person: rank_achieved} as mean, median, and top5/top10 %."""
    values = list(ranks.values())
    n = len(values)
    mean_rank = sum(values) / n

    # Median by hand: sort and take the middle value(s)
    sorted_vals = sorted(values)
    median_rank = (
        sorted_vals[n // 2]
        if n % 2 == 1
        else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
    )
    top5_pct = 100 * sum(1 for v in values if v < 5) / n
    top10_pct = 100 * sum(1 for v in values if v < 10) / n
    return {
        "mean_rank": mean_rank,
        "median_rank": median_rank,
        "top5_pct": top5_pct,
        "top10_pct": top10_pct,
    }


# ---------------------------------------------------------------------------
# section 5. statistical test: is the proposer's mean rank significantly
# better than the receiver's mean rank within a given run?
# ---------------------------------------------------------------------------

def proposer_advantage_significance(proposer_ranks_by_couple, receiver_ranks_by_couple):
    """Paired t-test + Wilcoxon signed-rank test on (proposer_rank - receiver_rank)
    per couple. mean_diff follows that same order: proposer mean - receiver mean."""
    mean_diff = (
        sum(proposer_ranks_by_couple) / len(proposer_ranks_by_couple)
        - sum(receiver_ranks_by_couple) / len(receiver_ranks_by_couple)
    )
    t_stat, t_pvalue = stats.ttest_rel(proposer_ranks_by_couple, receiver_ranks_by_couple)
    w_stat, w_pvalue = stats.wilcoxon(proposer_ranks_by_couple, receiver_ranks_by_couple)
    return {
        "mean_diff": mean_diff,
        "t_stat": t_stat,
        "t_pvalue": t_pvalue,
        "wilcoxon_stat": w_stat,
        "wilcoxon_pvalue": w_pvalue,
    }


# ---------------------------------------------------------------------------
# section 6. visualize the distribution of individual rank differences
# ---------------------------------------------------------------------------

def plot_diff_distribution(diffs_by_direction, labels, out_path="rank_difference_distribution.png"):
    """
    Histogram of the per-person rank differences (proposer - receiver) behind
    each side's mean difference, with a dashed line marking that side's mean.
    """
    colors = ["#4C72B0", "#DD8452"]

    fig, ax = plt.subplots(figsize=(8, 5))
    for diffs, label, color in zip(diffs_by_direction, labels, colors):
        diffs = np.asarray(diffs, dtype=float)
        ax.hist(diffs, bins=20, alpha=0.6, color=color, edgecolor="white", label=label)
        ax.axvline(diffs.mean(), color=color, linestyle="--", linewidth=2)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Rank difference (proposer - receiver)")
    ax.set_ylabel("Number of people")
    ax.set_title("Distribution of individual rank differences (proposer vs. receiver)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join("figures", out_path))
    plt.show()


# ---------------------------------------------------------------------------
# section 7. run both directions and report
# ---------------------------------------------------------------------------

def main():
    # Same algorithm, only swapping which side proposes
    matching_men_propose = deferred_acceptance(men_preferences, women_preferences)
    matching_women_propose = deferred_acceptance(women_preferences, men_preferences)

    # --- Ranks achieved by each side under each regime ---
    # matching_* is bidirectional (every man AND every woman maps to their partner)
    men_ranks_when_men_propose = ranks_achieved(matching_men_propose, men_preferences)
    women_ranks_when_men_propose = ranks_achieved(matching_men_propose, women_preferences)

    women_ranks_when_women_propose = ranks_achieved(matching_women_propose, women_preferences)
    men_ranks_when_women_propose = ranks_achieved(matching_women_propose, men_preferences)

    men_summary_proposing = summarize_ranks(men_ranks_when_men_propose)
    men_summary_receiving = summarize_ranks(men_ranks_when_women_propose)
    women_summary_proposing = summarize_ranks(women_ranks_when_women_propose)
    women_summary_receiving = summarize_ranks(women_ranks_when_men_propose)

    print("=== Mean/median rank achieved (0 = best possible partner) ===")
    print(f"Men,   proposing:  mean={men_summary_proposing['mean_rank']:.3f}  "
          f"median={men_summary_proposing['median_rank']:.1f}  "
          f"top5%={men_summary_proposing['top5_pct']:.1f}  "
          f"top10%={men_summary_proposing['top10_pct']:.1f}")
    print(f"Men,   receiving:  mean={men_summary_receiving['mean_rank']:.3f}  "
          f"median={men_summary_receiving['median_rank']:.1f}  "
          f"top5%={men_summary_receiving['top5_pct']:.1f}  "
          f"top10%={men_summary_receiving['top10_pct']:.1f}")
    print(f"Women, proposing:  mean={women_summary_proposing['mean_rank']:.3f}  "
          f"median={women_summary_proposing['median_rank']:.1f}  "
          f"top5%={women_summary_proposing['top5_pct']:.1f}  "
          f"top10%={women_summary_proposing['top10_pct']:.1f}")
    print(f"Women, receiving:  mean={women_summary_receiving['mean_rank']:.3f}  "
          f"median={women_summary_receiving['median_rank']:.1f}  "
          f"top5%={women_summary_receiving['top5_pct']:.1f}  "
          f"top10%={women_summary_receiving['top10_pct']:.1f}")
    print()

    print("=== Proposer advantage (receiving mean - proposing mean; positive = proposing helps) ===")
    men_gain = men_summary_receiving["mean_rank"] - men_summary_proposing["mean_rank"]
    women_gain = women_summary_receiving["mean_rank"] - women_summary_proposing["mean_rank"]
    print(f"Men's average rank improvement from proposing:   {men_gain:.3f}")
    print(f"Women's average rank improvement from proposing: {women_gain:.3f}")
    print()

    # --- Statistical significance of the proposer advantage, within each run ---
    # Pair each proposer with their own matched partner's rank (couple-by-couple)
    men_propose_husband_ranks = [men_ranks_when_men_propose[m] for m in men_preferences]
    men_propose_wife_ranks = [
        women_ranks_when_men_propose[matching_men_propose[m]] for m in men_preferences
    ]
    women_propose_wife_ranks = [women_ranks_when_women_propose[w] for w in women_preferences]
    women_propose_husband_ranks = [
        men_ranks_when_women_propose[matching_women_propose[w]] for w in women_preferences
    ]

    men_propose_test = proposer_advantage_significance(
        men_propose_husband_ranks, men_propose_wife_ranks
    )
    women_propose_test = proposer_advantage_significance(
        women_propose_wife_ranks, women_propose_husband_ranks
    )

    print("=== Statistical significance (paired by couple: proposer rank vs. matched receiver rank) ===")
    print(
        "Men propose, women receive -- mean diff (men - women)="
        f"{men_propose_test['mean_diff']:.3f}  "
        f"paired t-test: t={men_propose_test['t_stat']:.3f}, p={men_propose_test['t_pvalue']:.3e}; "
        f"Wilcoxon: W={men_propose_test['wilcoxon_stat']:.1f}, p={men_propose_test['wilcoxon_pvalue']:.3e}"
    )
    print(
        "Women propose, men receive -- mean diff (women - men)="
        f"{women_propose_test['mean_diff']:.3f}  "
        f"paired t-test: t={women_propose_test['t_stat']:.3f}, p={women_propose_test['t_pvalue']:.3e}; "
        f"Wilcoxon: W={women_propose_test['wilcoxon_stat']:.1f}, p={women_propose_test['wilcoxon_pvalue']:.3e}"
    )
    print()

    # --- Distribution of each side's individual rank differences ---
    men_propose_diffs = [
        p - r for p, r in zip(men_propose_husband_ranks, men_propose_wife_ranks)
    ]
    women_propose_diffs = [
        p - r for p, r in zip(women_propose_wife_ranks, women_propose_husband_ranks)
    ]

    plot_diff_distribution([men_propose_diffs, women_propose_diffs], ["Men", "Women"])
    print("Saved rank_difference_distribution.png")
    print()

    # --- Individual rank shift: proposing rank vs. receiving rank, per person ---
    men_shift = {
        m: men_ranks_when_men_propose[m] - men_ranks_when_women_propose[m] for m in men_preferences
    }
    women_shift = {
        w: women_ranks_when_women_propose[w] - women_ranks_when_men_propose[w]
        for w in women_preferences
    }

    men_no_worse = sum(1 for v in men_shift.values() if v <= 0)
    women_no_worse = sum(1 for v in women_shift.values() if v <= 0)
    men_strictly_better = sum(1 for v in men_shift.values() if v < 0)
    women_strictly_better = sum(1 for v in women_shift.values() if v < 0)

    print("=== Individual rank shift (proposing rank - receiving rank; negative = gained) ===")
    print(f"Men who did no worse proposing:   {men_no_worse}/100 "
          f"({men_strictly_better} strictly better)")
    print(f"Women who did no worse proposing: {women_no_worse}/100 "
          f"({women_strictly_better} strictly better)")


if __name__ == "__main__":
    main()

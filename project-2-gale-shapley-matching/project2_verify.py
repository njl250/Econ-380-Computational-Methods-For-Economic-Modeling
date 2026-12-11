"""
Project 2, Option 1: Verification

Self-contained verification script -- does NOT import anything from
project2.py. It reloads the market and re-implements deferred acceptance
from scratch, then runs four checks against the resulting matchings:

  1. Consistency check
  2. Completeness check
  3. Stability check
  4. No-harm check

For each check, this file states the criterion, states what a correct
result looks like, then runs the check and reports PASS/FAIL.
"""

# section 1. import packages
import json
import copy
import os
from collections import deque

# set the working directory to the folder where this file is stored
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# section 2. import the dataset
with open('market_balanced_100.json') as f:
    preference = json.load(f)
del f

men_preferences = copy.deepcopy(preference["men_preferences"])
women_preferences = copy.deepcopy(preference["women_preferences"])
del preference


# ---------------------------------------------------------------------------
# section 3. recreate the deferred acceptance algorithm (self-contained)
# ---------------------------------------------------------------------------

def deferred_acceptance(proposer_prefs, receiver_prefs):
    """
    Run Gale-Shapley deferred acceptance.

    proposer_prefs: {proposer_id: [receiver_id, ...]} ranked best to worst
    receiver_prefs: {receiver_id: [proposer_id, ...]} ranked best to worst

    Returns a dict mapping every proposer to their matched receiver
    (equivalently, every receiver to their matched proposer).
    """
    proposal_index = {p: 0 for p in proposer_prefs}
    receiver_rank = {
        r: {person: rank for rank, person in enumerate(prefs)}
        for r, prefs in receiver_prefs.items()
    }
    engaged = {}
    free_proposers = deque(proposer_prefs.keys())

    while free_proposers:
        proposer = free_proposers.popleft()
        prefs = proposer_prefs[proposer]
        target = prefs[proposal_index[proposer]]
        proposal_index[proposer] += 1

        current_partner = engaged.get(target)
        if current_partner is None:
            engaged[proposer] = target
            engaged[target] = proposer
        elif receiver_rank[target][proposer] < receiver_rank[target][current_partner]:
            del engaged[current_partner]
            engaged[proposer] = target
            engaged[target] = proposer
            free_proposers.append(current_partner)
        else:
            free_proposers.append(proposer)

    return engaged


# section 4. produce the two matchings under test
matching_men_propose = deferred_acceptance(men_preferences, women_preferences)
matching_women_propose = deferred_acceptance(women_preferences, men_preferences)


# ---------------------------------------------------------------------------
# section 5. consistency check
# ---------------------------------------------------------------------------
#
# Criterion: for every person X in a matching, if X is matched to Y then Y
# must be matched back to X (matching[matching[X]] == X), and no person may
# be claimed as the partner of more than one other person (a true one-to-one
# pairing, not just a mutual pointer).
#
# Correct result: zero contradictions -- every mutual link holds, and every
# partner value is claimed by exactly one person.

def check_consistency(matching, men_prefs, women_prefs):
    contradictions = 0

    # mutual-link check: X -> Y implies Y -> X
    for person, partner in matching.items():
        if matching.get(partner) != person:
            contradictions += 1

    # one-to-one check: each man appears as a partner value at most once,
    # and each woman appears as a partner value at most once
    men_ids = set(men_prefs.keys())
    women_ids = set(women_prefs.keys())

    partners_claimed_by_women = [matching[m] for m in men_ids if m in matching]
    partners_claimed_by_men = [matching[w] for w in women_ids if w in matching]

    if len(partners_claimed_by_women) != len(set(partners_claimed_by_women)):
        contradictions += len(partners_claimed_by_women) - len(set(partners_claimed_by_women))
    if len(partners_claimed_by_men) != len(set(partners_claimed_by_men)):
        contradictions += len(partners_claimed_by_men) - len(set(partners_claimed_by_men))

    return contradictions


# ---------------------------------------------------------------------------
# section 6. completeness check
# ---------------------------------------------------------------------------
#
# Criterion: every man in men_preferences and every woman in women_preferences
# is matched, and each appears in the matching exactly once as a key. Since
# the market is fully acceptable and balanced (100 men, 100 women), all 100
# men and all 100 women should end up matched.
#
# Correct result: matched men == the full set of men, matched women == the
# full set of women, and the counts equal len(men_preferences) /
# len(women_preferences) with no duplicates.

def check_completeness(matching, men_prefs, women_prefs):
    men_ids = set(men_prefs.keys())
    women_ids = set(women_prefs.keys())

    matched_men = [p for p in matching if p in men_ids]
    matched_women = [p for p in matching if p in women_ids]

    missing_men = men_ids - set(matched_men)
    missing_women = women_ids - set(matched_women)
    duplicate_men = len(matched_men) - len(set(matched_men))
    duplicate_women = len(matched_women) - len(set(matched_women))

    all_partners_valid = all(
        (matching[m] in women_ids if m in men_ids else matching[m] in men_ids)
        for m in matching
    )

    complete = (
        not missing_men
        and not missing_women
        and duplicate_men == 0
        and duplicate_women == 0
        and all_partners_valid
    )
    return complete, len(matched_men), len(matched_women), len(missing_men), len(missing_women)


# ---------------------------------------------------------------------------
# section 7. stability check
# ---------------------------------------------------------------------------
#
# Criterion: a matching is stable if it contains no blocking pair -- a man m
# and woman w, not matched to each other, who each prefer the other to their
# own current partner.
#
# Correct result: zero blocking pairs. Checked for both matchings (the
# men-propose matching and the women-propose matching), since each should
# independently be stable.

def count_blocking_pairs(matching, men_prefs, women_prefs):
    men_rank = {
        m: {w: i for i, w in enumerate(prefs)} for m, prefs in men_prefs.items()
    }
    women_rank = {
        w: {m: i for i, m in enumerate(prefs)} for w, prefs in women_prefs.items()
    }

    blocking = 0
    for m in men_prefs:
        m_partner = matching[m]
        m_partner_rank = men_rank[m][m_partner]
        for w in women_prefs:
            if matching[m] == w:
                continue
            if men_rank[m][w] >= m_partner_rank:
                continue
            w_partner = matching[w]
            w_partner_rank = women_rank[w][w_partner]
            if women_rank[w][m] < w_partner_rank:
                blocking += 1
    return blocking


# ---------------------------------------------------------------------------
# section 8. no-harm check
# ---------------------------------------------------------------------------
#
# Criterion: the deferred-acceptance no-harm theorem says nobody is ever made
# strictly worse off by their own side being the proposer. For every man,
# his rank of his partner when men propose should be no worse (<=) than his
# rank of his partner when women propose; symmetrically for every woman.
#
# Correct result: zero people do worse when their own side proposes. Even
# one violation indicates a bug in the algorithm, not a judgement call.

def rank_of_partner(person, partner, prefs):
    return prefs[person].index(partner)


def check_no_harm(matching_men_propose, matching_women_propose, men_prefs, women_prefs):
    men_worse_off = 0
    for m in men_prefs:
        rank_when_men_propose = rank_of_partner(m, matching_men_propose[m], men_prefs)
        rank_when_women_propose = rank_of_partner(m, matching_women_propose[m], men_prefs)
        if rank_when_men_propose > rank_when_women_propose:
            men_worse_off += 1

    women_worse_off = 0
    for w in women_prefs:
        rank_when_women_propose = rank_of_partner(w, matching_women_propose[w], women_prefs)
        rank_when_men_propose = rank_of_partner(w, matching_men_propose[w], women_prefs)
        if rank_when_women_propose > rank_when_men_propose:
            women_worse_off += 1

    return men_worse_off, women_worse_off


# ---------------------------------------------------------------------------
# section 9. run all checks and report
# ---------------------------------------------------------------------------

def main():
    print("=== 1. Consistency check ===")
    print("Criterion: if X is matched to Y, then Y must be matched to X, and")
    print("no person may be claimed as a partner by more than one other person.")
    print("Correct result: zero contradictions.")
    contradictions_men_propose = check_consistency(matching_men_propose, men_preferences, women_preferences)
    contradictions_women_propose = check_consistency(matching_women_propose, men_preferences, women_preferences)
    print(f"Men-propose matching contradictions:   {contradictions_men_propose} "
          f"({'PASS' if contradictions_men_propose == 0 else 'FAIL'})")
    print(f"Women-propose matching contradictions: {contradictions_women_propose} "
          f"({'PASS' if contradictions_women_propose == 0 else 'FAIL'})")
    print()

    print("=== 2. Completeness check ===")
    print("Criterion: every man and every woman is matched exactly once, and")
    print("every partner listed belongs to the opposite side.")
    print(f"Correct result: {len(men_preferences)} men and {len(women_preferences)} "
          f"women matched, with none missing or duplicated.")
    complete_mp, matched_men_mp, matched_women_mp, missing_men_mp, missing_women_mp = check_completeness(
        matching_men_propose, men_preferences, women_preferences
    )
    complete_wp, matched_men_wp, matched_women_wp, missing_men_wp, missing_women_wp = check_completeness(
        matching_women_propose, men_preferences, women_preferences
    )
    print(f"Men-propose matching:   {matched_men_mp} men, {matched_women_mp} women matched, "
          f"{missing_men_mp} men missing, {missing_women_mp} women missing "
          f"({'PASS' if complete_mp else 'FAIL'})")
    print(f"Women-propose matching: {matched_men_wp} men, {matched_women_wp} women matched, "
          f"{missing_men_wp} men missing, {missing_women_wp} women missing "
          f"({'PASS' if complete_wp else 'FAIL'})")
    print()

    print("=== 3. Stability check ===")
    print("Criterion: no blocking pair exists -- a man and woman, not matched")
    print("to each other, who both prefer each other to their current partner.")
    print("Correct result: zero blocking pairs, in both matchings.")
    blocking_men_propose = count_blocking_pairs(matching_men_propose, men_preferences, women_preferences)
    blocking_women_propose = count_blocking_pairs(matching_women_propose, men_preferences, women_preferences)
    print(f"Men-propose matching blocking pairs:   {blocking_men_propose} "
          f"({'PASS' if blocking_men_propose == 0 else 'FAIL'})")
    print(f"Women-propose matching blocking pairs: {blocking_women_propose} "
          f"({'PASS' if blocking_women_propose == 0 else 'FAIL'})")
    print()

    print("=== 4. No-harm check ===")
    print("Criterion: nobody is made strictly worse off by their own side")
    print("proposing. Each person's rank of their partner when their own side")
    print("proposes must be no worse than their rank when the other side proposes.")
    print("Correct result: zero people do worse when their own side proposes.")
    men_worse_off, women_worse_off = check_no_harm(
        matching_men_propose, matching_women_propose, men_preferences, women_preferences
    )
    print(f"Men made worse off by men proposing:     {men_worse_off} "
          f"({'PASS' if men_worse_off == 0 else 'FAIL'})")
    print(f"Women made worse off by women proposing: {women_worse_off} "
          f"({'PASS' if women_worse_off == 0 else 'FAIL'})")


if __name__ == "__main__":
    main()

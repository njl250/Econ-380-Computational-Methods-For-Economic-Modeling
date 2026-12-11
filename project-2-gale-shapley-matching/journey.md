## Context

When two sides of a market have to be paired up — applicants and jobs, students and schools, doctors and hospitals — an algorithm decides who ends up with whom. Gale-Shapley’s deferred acceptance is the standard answer, and it comes with a guarantee: the result is stable, meaning no two people would both rather abandon their assignment for each other.
However, Stability tells you the matching won’t fall apart. It does not tell you whether the outcome is fair, who it favors, or — when there aren’t enough positions to go around — who gets left out.

In this module, you will pick one of the two projects to work on, and each of them will ask you to confront something the algorithm cannot decide for you.

**Choose one Option:**
Pick Option 1 or Option 2. They are comparable in size and difficulty, and both are graded on the same scale.

You are welcome to do both — some of you will want to, and the code from one carries over to the other almost entirely. If you submit both, you are graded on whichever option you did better on. The second one carries no risk to your grade.

**I chose to do Option 1**

- **The scenario:** 100 people on each side, balanced
- **Preferences:** Everyone have a strict preference
- **What you must decide:** How do you prove an advantage exists?

### Option 1: Does it matter who proposes?

market_balanced_100.jsonDownload market_balanced_100.json contains a balanced market: 100 men and 100 women. Every person ranks all 100 people on the other side, from most preferred (position 0) to least preferred (position 99). Nobody is unacceptable to anyone — everyone will end up matched.

The file has two dictionaries, `men_preferences` and `women_preferences`, each mapping a person to their complete ranked list.

**The claim you have to test**
First, you will need to develop a script that implement the deferred acceptance algorithm that produce a stable solution (and you need to verify that the output is indeed stable).

In addition, there is a well-known claim about deferred acceptance:

> Whoever proposes gets the better outcome.

Your job is to determine whether that is true in this market, and by how much.

The challenge is that even if the algorithm leads to a stable matching outcome, it does not tell you how to measure “better outcome.” That is your decision. Deciding what to measure is the hard part of applied economics.

Before you write measurement code, write down in your journey file:

- How do you plan to implement the algorithm and get a result
- How do you verify if the outcome is stable
- What would it mean for one side to be “better off”? Give a definition precise enough that a number could settle it.
- What number would you compute to detect it? Why that one?
- What would the number look like if the claim were false? Commit to this before you run anything — otherwise any result will look like confirmation.
- Is one number enough? If two reasonable measures disagreed, which would you believe, and why?
- What are the implications for decision makers (or policy makers)?

Plan each step in `project2_journey.md` before you build it. *example workflow*

1. **Step 1** — Load the market. Read the JSON and pull out the two preference dictionaries.
2. **Step 2** — Set up your bookkeeping. Decide what you need to track while the algorithm runs: who is still free, who is currently engaged to whom, and how far down their list each proposer has gotten. Writing this down before coding is most of the work.
3. **Step 3** — Sketch the process as pseudocode, and then build it (make sure the algorithm is reusable so that you don't have to rebuild it every time)
4. **Step 4** — implement the algorithm and produce an output
5. **Step 5.** Define your measurement of "better outcome"
6. **Step 6.** Run the algorithm both ways (i.e., Once with men proposing, once with women proposing)
7. **Step 7.** — Apply the measurement you designed. Report it clearly enough that a reader could disagree with your choice of measure and still understand what you found.

**Verifying**
name the criterion, state what a correct result looks like, then check it. Write these in `project2_verify.py`, self-contained — don’t import from `project2.py`, recreate what you need.

Both options must include:

- **Consistency check.** If X is matched to Y, then Y is matched to X, and nobody appears twice. If correct: zero contradictions.
- **Completeness check.** The right number of people are matched, and everyone matched appears exactly once.

Option 1 must also include:

- **Stability check.** A matching is stable if no blocking pair exists: two people, not matched to each other, who would both rather be together than stay with what they have. If correct: zero blocking pairs, in both directions. (For the extension: someone unmatched counts as wanting to escape, so an unmatched person can be half of a blocking pair.)
- **The no-harm check.** There is a theorem that says nobody is ever made strictly worse off by their own side being the proposer. Check it: for every person, compare their partner under both directions. If correct: zero people do worse when their own side proposes. If your code reports even one, you have a bug — this check is a guaranteed bug detector, not a judgement call.

---

## Planning

# Project 2 Journey Log

**Selected Option:** Option 1 (Does it matter who proposes?)

---

## Option 1 Initial Planning and Hypotheses

### 1. Algorithm Implementation Plan

**Data Structure:**
To track preferences and current states, I will set up three key components:
* **Proposer state:** A dictionary or array tracking the current proposal index for each person (e.g., `proposer_progress = {person: 0}`).
* **Free list/queue:** A dynamic list maintaining all currently unengaged proposers.
* **Receiver state:** A dictionary mapping each receiver to their current tentatively accepted partner (e.g., `receiver_matches = {woman: man}`).

**Proposal Mechanics:**
* Pop an unengaged proposer from the free list.
* The proposer identifies their highest-ranked target they haven't proposed to yet based on their progress index.
* The target evaluates the proposer:
  - If the target is currently free, they tentatively match.
  - If the target is currently matched, they compare their current partner against the new proposer using their own preference list.
  - If the target prefers the new proposer, they break the old match (sending the former partner back to the free list) and tentatively match with the new proposer.
  - If the target prefers their current partner, they reject the new proposer (the proposer remains free).
* Repeat this process until the free list is completely empty.

---

### 2. Verification Plan (Stability)

**Definition of a Blocking Pair:**
A pair (m, w) who are NOT matched to each other, but where both conditions hold:
* m prefers w over his assigned partner M(m).
* w prefers m over her assigned partner M(w).

**Verification Algorithm:**
* Iterate through every possible (m, w) pair in the market.
* Check if m ranks w strictly higher than his assigned match in the generated matching.
* If true, check if w ranks m strictly higher than her assigned match.
* If both conditions hold for any pair, flag it as a blocking pair. A valid stable matching must yield exactly zero blocking pairs.

---

### 3. Measurement Plan: Quantifying Proposer Advantage

**1. Primary Definition of "Better Off"**
A side is better off if its members end up with partners who sit higher up on their personal preference lists. Because preferences are strict rankings starting at index 0 (best possible choice) down to index 99 (worst possible choice), a lower rank index represents a strictly better outcome for that individual.

**2. Primary Number to Compute: Mean Rank Achieved**
Calculate the average preference rank index of matched partners for each side across both algorithm runs:
* **Men's Average Rank when Men Propose** vs. **Men's Average Rank when Women Propose**
* **Women's Average Rank when Women Propose** vs. **Women's Average Rank when Men Propose**

**Why this metric:**
The mean captures the total system efficiency for a given side. Because every individual on a side is weighted equally, it reflects aggregate satisfaction across all 100 participants.

**3. Secondary Supporting Metrics & Statistical Tests**
To prevent a few outliers from distorting the conclusion and prove statistical significance, compute these complementary distributions and formal tests:
* **Median Rank:** Identifies the outcome for the typical participant on each side.
* **Top 5 / Top 10 Match Percentage:** The proportion of individuals on a side receiving one of their top 5 (indices 0–4) or top 10 (indices 0–9) preferences.
* **Individual Rank Shift:** For every single person i, compute Rank_i(Partner when Proposing) - Rank_i(Partner when Receiving). A negative number indicates an individual who personally gained by proposing.
* **Paired t-test:** A parametric statistical test evaluating whether the mean paired rank differences across the 100 individuals under both algorithm states are significantly different from zero (reporting t-statistic and p-value).
* **Wilcoxon Signed-Rank Test:** A non-parametric paired test evaluating rank differences without assuming normality, acting as a robust check for ordinal preference data (reporting W-statistic and p-value).

**4. False-Claim Benchmark (Commitment Before Running)**
If the claim *"whoever proposes gets the better outcome"* were false in this market:
* The difference between **Men's Mean Rank when Men Propose** and **Men's Mean Rank when Women Propose** would be **0** (or statistically negligible).
* The paired t-test and Wilcoxon signed-rank test would yield p-values greater than 0.05, failing to show statistical significance.
* The individual rank shift for every person would be 0, meaning the market yields a unique stable matching regardless of who initiates proposals.

**5. Handling Measure Disagreements**
If the primary metric (Mean Rank) and secondary metrics (Median or Distribution) point in opposite directions—for instance, if proposing improves the average rank but worsens the median due to heavy penalization of a few individuals—I will rely on **Mean Rank as the decisive measure**. In matching market theory, total ordinal rank sum directly measures aggregate utilitarian welfare across the population. However, any divergence in the median or variance will be explicitly reported as a distributional trade-off.

---

### 4. Policy and Real-World Implications

**Market Design Impact:**
Demonstrating a measurable proposer advantage proves that market rules are not neutral: the algorithm's structure inherently assigns structural power. In real-world market design (such as assigning medical graduates to residency programs or students to public schools), giving applicants the proposing role intentionally favors candidate welfare over institutional preferences. Policy makers must consciously choose which side to privilege when designing matching platforms.

### Pseudocode For Gale-Shapley Algorithm

```
FUNCTION DeferredAcceptance(proposer_prefs, receiver_prefs):
    // Step 1: Initialize bookkeeping tracking structures
    free_proposers = Queue(ALL_PROPOSERS)
    proposer_progress = Map(proposer -> 0)       // Tracks next preference index to propose to
    tentative_matches = Map(receiver -> NULL)    // Tracks current partner for each receiver

    // Step 2: Proposal-and-response loop
    WHILE free_proposers is NOT empty:
        proposer = free_proposers.pop()
        
        // Find the target receiver based on proposer's current progress index
        target_index = proposer_progress[proposer]
        target_receiver = proposer_prefs[proposer][target_index]
        
        // Advance progress index for next attempt if rejected
        proposer_progress[proposer] += 1
        
        current_partner = tentative_matches[target_receiver]
        
        IF current_partner is NULL:
            // Target is free -> accept proposal tentatively
            tentative_matches[target_receiver] = proposer
            
        ELSE:
            // Target is currently matched -> compare existing vs new proposer
            target_ranking = receiver_prefs[target_receiver]
            
            IF target_ranking.indexOf(proposer) < target_ranking.indexOf(current_partner):
                // Target prefers new proposer -> switch partner and free old partner
                tentative_matches[target_receiver] = proposer
                free_proposers.push(current_partner)
            ELSE:
                // Target prefers current partner -> reject new proposer (remains free)
                free_proposers.push(proposer)

    // Step 3: Format output as bi-directional match map
    RETURN tentative_matches
END FUNCTION
```

### Pseudocode For Verifying Stability of Pairs

```
FUNCTION VerifyStability(matching, proposer_prefs, receiver_prefs):
    blocking_pairs = List()
    
    FOR EACH proposer IN proposer_prefs:
        current_match = matching[proposer]
        proposer_ranking = proposer_prefs[proposer]
        
        // Check all targets that proposer prefers OVER their assigned match
        FOR EACH target IN proposer_ranking BEFORE current_match:
            target_match = matching[target]
            target_ranking = receiver_prefs[target]
            
            // Check if target also prefers this proposer OVER their assigned match
            IF target_ranking.indexOf(proposer) < target_ranking.indexOf(target_match):
                blocking_pairs.add((proposer, target))
                
    RETURN blocking_pairs
END FUNCTION
```

## AI Interaction

I first told Claude to read the context of the problem I am trying to solve. I provided my plan of implementing the Gale Shapley algorithm using psuedocode and defined being "better off." The code ran perfectly and did evaluate that when men proposed, they were better off than women, and when women proposed, they were better off than men.

However, I wanted to know if these differences were statistically significant. I then asked Claude to use statistical tests such as the t-test and the Signed-Rank test to evaluate the claim that whoever proposes gets the better outcome. I used both the parametric and non-parametric versions of comparing means because I defined "better off" using a ranking system, where the higher up a partner is on a proposer's preferences (lower number), the better. I also used Claude to generate a histogram to evaluate whether the distribution of mean differences is approximately normal. This validates whether we should use the t-test or the Wilcoxon Signed-Rank Test.

I then noticed that everytime I open my `project2.py` in VS Code, my working directory was reset and the code wouldn't run. I used Claude to explicitly reference the folder that the dataset was located in, this way my code would run anytime (line 21).

To verify that my code produced in `project2.py` was producing the correct results, I used Claude to write code for the consistency, completeness, stability, and no-harm checks. I defined the problem, the expected result, and how I wanted to implement the verification. Then AI wrote code to test it, and all tests passed.

Finally, the text that I wrote in `project2_journey.md` is entirely my own, but I used AI to assist with formatting the different subsections.

## Reflection

### What I Measured

To quantify how much "better-off" a person was I looked at each proposer's partner and how high they were on their preferences list. If they were their first choice, they were assigned a 1; if they were their 90th choice, they were assigned 90. Since Python uses indexing starting from 0, the first choice corresponded to index 0. I added 1 to all indexing values to determine "better off."

I ran the Gale Shapley algorithm when men propose first and when women propose first and calculated the average and median of the "better off" metrics for each group. I also calculated the percentage of men and women reeiving their top 5 or top 10 preferences.

### Evaluating the claim

To evaluate the claim that "whoever proposes gets the better outcome," I evaluated the metrics described above. Qualitatively, we can see that when men propose and woman recieve, men have a considerably lower mean (4.040) and median (3.0) (and thus are "better off"), meaning thaat on average men are proposing to people higher on their list. 68% of men are also proposing to a top 5 choice and 93% are proposing to a top 10 choice. Consequently, 22% of women are receiving their top 5 choice and 39% their top 10 choice. When women propose first, the women are better off (mean of 4.010, median of 3.0, 66% top 5, and 93% top 10), where as the statistics for men receiving include (mean of 21.200, median of 15.0, 20% top 5, and 41% top 10).

While these summary statistics are great, the only way to test that these differences are not due to chance alone, I testing the following null and alternative hypotheses:

H0: The mean difference when men(women) propose first and women(men) propose first is 0.

H1: The mean difference when men(women) propose first and women(men) propose first is not 0.

I used the parametric t-test and the nonparametric Signed-Rank test which accounts for non-normality in ordinal rankings (which is how I defined "better off"). As seen in the histogram, the mean differences are left-skewed, and thus not normally distributed. Therefore, we should rely on the Wilcoxon Signed-Rank test.

When men propose and women recieve (magnitude of mean difference is 15.570), both tests yield highly statistically significant results with a p-value << 0.01. When women propose and men recieve (magnitude of mean difference is 17.190), both tests also yield a p-value << 0.01. Therefore I reject the null hypothesis and conclude that these differences in outcomes are statistically significant and unlikely to occur due to chance alone. The claim that when men propose, men do significantly better, and when women propose, women do significantly better is true in the real market. This result has economic implications for how application-based school, job, and residency programs operate.

### Algorithm Stability and Correctness

My algorithm produced a stable matching in both directions. My verification check essentially proved that the mapping from men to women is bijective. Since the cardinalities of the set of men and the set of women are equal (each 100) and each man is paired with exactly one women, we concluded that the algorithm produces a stable outcome.

However, whether this algorithm is "correct" depends, because there is not necessarily one unique pairing for each individual. Instead the algorithm finds a proposer-side neutral outcome. In the proposer's eyes, this outcome is stable and perfect, but this is not necessarily true if the recieving side were to propose. While the algorithm is deterministic (meaning if we let men propose each time and men's preferences don't change, we end up with the same pairings), we can't conclude that the algorithm is neutral because it clearly favors the side that is proposing.

### Who Would I Let Propose?

If I were designing a real matching market, I would let the more vulnerable side propose. For example, NYC uses a similar matching algorithm to pair students with a particular high school. Each student has their own preferences of high schools they want to attend and each institution is looking for a specific subset of the applicant pool. I would argue that the applicant/student is more vulnerable because their own individual success may be derived from the school they attend. Individuals also cannot easily diversify risk. They suffer more from a poor match than the institution does. Conversely, institutions host a variety of individuals and are able to easily diversify risk and reduce the probability of admitting a "non-ideal" student.

### Did the Results Surprise Me?

The results matched my prediction and did not surprise me. Since there can be many stable pairings of men and women, the algorithm favors the proposing side. While all stable outcomes may be considered a Pareto optimum, the dstribution of pairings may not be fair from an equity standpoint. Therefore, it is important for policymakers or institutions that use matching algorithms to evaluate algorithmic fairness and consider other aspects of the two sides of the market, such as which side can diversify risk more, or which side may suffer more from a weak matching.

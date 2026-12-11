#### Project 6: Fair Trades, Unfair World?

### The question this project answers:
## In Project 1 you watched five people with identical fair odds drift apart on luck alone. Five people could show you that it can happen. This week you have the tools to ask what happens to a whole economy, how fast, and whether anything stops it.

Here is the economy. A thousand people each start with the same wealth. Every round, everyone is paired with a random partner and the pair flips a fair coin. The loser hands the winner 10% of the poorer partner’s wealth. Nobody produces anything, nobody is smarter than anyone else, no trade is rigged, and the total wealth in the economy never changes by a single cent.

# Where does the wealth end up after ten thousand rounds?

# Write your answer down now, before any coding: the Gini coefficient you expect (0 is perfect equality, 1 is one person holding everything), and the share of all wealth you expect the ten richest people to hold.

Before coding, I expect wealth to end up away from most people and in the hands of a small elite minority of the entire population. I would expect the Gini coefficient to be extremely close to 1 (maybe around 0.95) and the share of all wealth that the top-ten richest people hold will probably be around 90% (very high). These numbers are just my educated guesses, because we see that in the world we live in today, wealth inequality is extremely prevalent in many developed and developing countries. Even though the average change in wealth will be zero, over time we will see thart the average is not going to describe the "typical" outcome, but rather likely be pulled to the right. I expect a right-skewed outcome distribution.

This economy is a published model. Brian Hayes named it the yard-sale model in 2002; Bruce Boghosian and coauthors turned it into a research programme, and his 2019 Scientific American article “Is Inequality Inevitable?” is the accessible statement. You are replicating their central result and then extending it.

### Planning

# State the rule of one round in your own words. What does one agent’s wealth look like after a round in which they win? Lose?

When two agents (A and B) are paired up to trade (flip a coin), they look at who is poorer (min(w_A, w_B)).

If agent A wins, they take the following from Agent B:

w_A' = w_A + 0.10 x min(w_A, w_B)

If Agent B wins, they take the following from Agent A:

w_A' = w_A - 0.10 x min(w_A, w_B)

When trading with a richer partner, if the poorer person wins, wealth increases by 10% of their own wealth and if the poorer person loses, wealth decreases by 10% of their own wealth.

When trading with a poorer partner, if the richer partner wins, wealth increases by 10% of their partner's wealth and if the richer partner loses, wealth decreases by 10% of their partner's wealth.

# Is any agent expected to gain from a round? Think about a fair coin and a stake that is the same for both partners. Write down what this implies for the average wealth of an agent over many economies, and keep it: it is one of your verification checks.

Since a fair coin has a 50% chance of heads and a 50% chance of tails, there is a 50/50 chance of winning/losing. Therefore on average, E[Δw_i] = 0 (the expected change in an indivudal's wealth is 0).

The expected value for the Δw_A is as follows:

E[Δw_A] = (0.50 x w_A') + (0.50 x -w_A') = 0

Since the expected change in wealth is 0 for every agent in the economy, the average wealth of an agent over many economies (assuming independent economies) must remain constant.

E[w_tot] = (SUM(E[w_i]) from 1 to N) / N = w_0 = 100 (initial wealth).

w_tot is therefore N x E[w_tot] = Nw_0 = 100N. This ensures that wealth is 
conserved" in the economy. On average, no wealth is gained or lost overall.

# Commit to your predictions for the Gini and the top-10 share after 10,000 rounds, and say in one sentence why.

After 10,000 rounds, I predict a high Gini coefficient (around 0.95) and the richest agents holding a high percentage of all wealth (around 90%). Since stakes are proportional to the poorer person's wealth (min(w_A, w_B)), losing creates more downward pressure for low-wealth agents making it harder for those individuals to gain back some wealth. Over time, total wealth becomes concentrated in the hands of a small elite group of richer people.

# How is this loop different from Module 5’s? (Hint: there, each period depended on the last, and the path was the object. Here, one economy is one path, and Part 3 of the async material told you what one path is worth.)

Module 5's loop (which modled the Solow-Swan Growth Model) ensured that the economy stepped forward from one period to the next period. A future period's capital stock depended on the previous year's capital stock and the loop continued until a steady-state k* was reached within a given tolerance. In other words, each iteration (year) of the loop depended on each other. In project 6, the loop iterates independent repetitions of the same economic experiment (the coin flip). Independence is important because each round essentially "starts fresh" and there is no additional knowledge gained in the current round based on previous rounds. Each round essentially simulates a new economy and runs the experiment, allowing us to generate a distribution of wealth outcomes for many economies, not just one economy, like in previous modules.

### Inner-Loop Pseudocode (One Economy)

wealth = array_of_size_N(100.0)  # Everyone starts with 100

FOR round FROM 1 TO 20000:
    # 1. Trade among all agents
    wealth = one_round(wealth, rng)
    
    # 2. Periodically record path statistics
    IF round IN sample_rounds:
        record_gini(round, calculate_gini(wealth))
        record_top10_share(round, calculate_top10_share(wealth))

### Outer-Loop Pseudocode (Multiple Independent Economies)

FOR trial IN 1 TO num_trials:
    
    wealth = initialize_wealth(N=1000, w0=100)
    
    # INNER LOOP: Time evolution within one economy (Path)
    FOR round IN 1 TO total_rounds:
        wealth = one_round(wealth)
    
    record_final_metrics(wealth)

compute_mean_and_confidence_intervals()

### The Setup

| Symbol | Meaning | Value |
|--------|---------|-------|
| N | number of agents | 1,000 |
| w₀ | everyone’s starting wealth | 100 |
| f | fraction of the poorer partner’s wealth at stake | 0.10 |
| rounds | rounds of trading | 10,000 (20,000 for the long view) |

One round: draw a random pairing of all N agents. For each pair, the stake is f * min(w_a, w_b). Flip a fair coin; the loser’s wealth falls by the stake and the winner’s rises by it.

Report inequality two ways: the Gini coefficient and the share of all wealth held by the ten richest agents (1% of the population). The Gini of a wealth vector w sorted ascending, with n agents, is

G = 2 * sum(i * w_i for i = 1..n) / (n * sum(w)) - (n + 1) / n

Write it as a function and check it on two vectors whose Gini you know (everyone equal has a Gini coefficient of 0; one agent with everything has a Gini coefficient of 1).

### Gini Coefficient Pseudocode

FUNCTION compute_gini(wealth_vector):
    n = LENGTH(wealth_vector)
    
    # 1. Sort wealth in ascending order (w_1 <= w_2 <= ... <= w_n)
    sorted_wealth = SORT_ASCENDING(wealth_vector)
    
    # 2. Compute total wealth sum
    total_wealth = SUM(sorted_wealth)
    
    # 3. Compute weighted sum (1-indexed: i * w_i)
    weighted_sum = 0
    FOR i FROM 1 TO n:
        weighted_sum = weighted_sum + (i * sorted_wealth[i])
        
    # 4. Apply the Gini formula
    gini = (2 * weighted_sum) / (n * total_wealth) - (n + 1) / n
    
    RETURN gini

### Top-10 Fractional Share Pseudocode

FUNCTION compute_top10_share(wealth_vector):
    # 1. Sort wealth in descending order (richest first)
    sorted_descending = SORT_DESCENDING(wealth_vector)
    
    # 2. Sum wealth of the 10 richest agents
    top10_wealth = SUM(sorted_descending[1 TO 10])
    
    # 3. Compute total wealth across all agents
    total_wealth = SUM(wealth_vector)
    
    # 4. Compute top-10 share
    top10_share = top10_wealth / total_wealth
    
    RETURN top10_share

### Step 0: Make a prediction

Write down your prediction now, before any coding: the Gini coefficient you expect (0 is perfect equality, 1 is one person holding everything), and the share of all wealth you expect the ten richest people to hold. What is your best guess and why?

My expected Gini Coefficient is 0.95, and my expected Top-10 Wealth Share is 0.90. These are just estimates, and honestly the numbers may be even higher. Every time the poorer individual loses, the loss is "larger," than if the rich person loses. Additionally, every time an agent loses, the stakes decrease meaning the losses for poorer individuals become harder and harder. Over time, total wealth gets concentrated in the hands of a small, elite fraction of the population.

### Step 1: One round

Write one_round(w, rng) that takes the wealth vector and returns the new one. Test it on a small economy by hand, four or six agents, before scaling up: print before and after, and check that total wealth did not change.

I will test this by hand on a small economy of only 4 agents.

w_0 = [100, 100, 100, 100]

w_tot = 100 + 100 + 100 + 100 = 400 (initial total wealth)

# Pair 1: Agent 1 and Agent 3

Stake = f x min(w_1, w_3) = 0.10 x min(100, 100) = 10

Assume after a coin flip, Agent 1 wins 

w_1 = 100 + 10 = 110

w_3 = 100 - 10 = 90

w_tot = 110 + 90 = 200 (total wealth is conserved)

# Pair 2: Agent 0 and Agent 2

Stake = 0.10 x min(100, 100) = 10

Agent 2 wins

w_0 = 100 - 10 = 90

w_2 = 100 + 10 = 110

w' = [90, 110, 110, 90]

w_tot = 90 + 110 + 110 + 90 = 400 (Final total wealth)

ΔW_tot = 400 - 400 = 0.

When coding the loop, be sure to use a consistent seed, and ensure that the seed is defined outside of the loop, so that we don't repeatedly draw from the first number in the pseudorandom number generator.

### Step 2: One economy over time

Run 20,000 rounds. Record the Gini and the top-10 share every few hundred rounds and plot both against rounds. Plot the wealth distribution itself at rounds 0, 1,000, 5,000 and 20,000 as histograms (a log scale on the wealth axis will help you see it). Report: the Gini at 1,000, 5,000, 10,000 and 20,000 rounds; the richest agent’s share at the end; the median agent’s wealth at the end; and the share of agents holding less than 1 unit, having started with 100.

For the plot, make all 4 histograms appear in four sub-figures. Use a log-scale. Also, add a dashed line for the mean and another dashed line for the median and label them.

### Step 2 Results (one economy, seed = 380)

| Metric | Value |
|--------|-------|
| Gini at round 1,000 | 0.8064 |
| Gini at round 5,000 | 0.9507 |
| Gini at round 10,000 | 0.9744 |
| Gini at round 20,000 | 0.9852 |
| Top-10 share at round 10,000 | 57.16% |
| Top-10 share at round 20,000 | 73.45% |
| Richest agent’s share at the end (round 20,000) | 15.24% |
| Median agent’s wealth at the end (round 20,000) | 1.645 × 10^-20 |
| Share of agents holding less than 1 unit (round 20,000) | 92.30% |

These come from a single economy (one path), so they are single values without intervals; Step 3 replicates to get intervals.

![Gini and top-10 share over time](step2_inequality_path.png)

![Wealth distribution at rounds 0, 1,000, 5,000 and 20,000](step2_wealth_histograms.png)

# Compare with your prediction.

My prediction about the gini coefficient (0.95), is not that far off from where the economy ended up after 20,000 trades (Gini = 0.985). This demonstrates that over time, inequality drastically increased. Furthermore, the top-10 share was 73.5% which was high, but not as exaggerated as I had predicted. Overall, this shows how inequality evolved over time and how wealth became concentrated in a small proportion of individuals. These are the rich winners that essentially kept getting richer.

An interesting observation is that the mean progressively moves further and further away from the median. The median agent has practically no units to themselves (92.3% have less than 1 unit). This goes to show that you cannot rely on the mean alone to estimate how much wealth an individual will have later on. Wealth is distributed, and the distribution become more skewed right over time.

### Step 3: Many economies — the replication pattern

One economy is one path. Run at least 20 independent economies (different seeds) for 5,000 rounds each and report the mean Gini across them with its standard error and 95% interval. Then, for at least 10 economies, record the number of rounds until the ten richest hold half of all wealth, using a while loop with an iteration cap and a status, and report the distribution of that time (median, min, max).

For the first part, run it on 30 independent economies for 5,000 rounds each. Make a histogram of the sample mean and demonstrate its 95% confidence interval. Also overlay a normal distribution over the histogram to see the Central Limit Theorem in action. Also, make another plot for the Gini confidence interval for each sample and show which ones capture the true mean. To demonstrate the Law of Large Numbers, draw a convergence plot for the different economies and show that they converge to the mean wealth of 100.

For the next part, also use 30 economies, but use an iteration cap of 10,000 and a tolerance of 1E-9. This will ensure that the loop terminates when the 10 richest individuals hold around 50% of all wealth. The status should return whether the loop converged, or failed to converge in the maximum iteration count. Then plot the distribution as a histogram

### Step 3 Results

#### Part A: 30 independent economies, 5,000 rounds each

| Metric | Value |
|--------|-------|
| Mean Gini | 0.9485 |
| Standard error of the mean Gini | 0.0004 |
| Mean wealth per economy | 100 in all 30 (conserved) |

**Mean Gini:** 0.9485, 95% CI [0.9477, 0.9494]

![Sampling distribution of the mean Gini with normal overlay](step3_gini_sampling.png)

![Law of Large Numbers: running average wealth converges to 100](step3_lln_convergence.png)

#### Confidence interval coverage: 20 samples of 30 economies each

**True mean Gini (grand mean of all 600 economies):** 0.9487

**Intervals that capture the true mean:** 19 of 20 (95%)

**The one interval that misses (sample 11):** 95% CI [0.9490, 0.9502]

![95% confidence intervals for the mean Gini](step3_gini_ci_coverage.png)

#### Part B: rounds until the ten richest hold half of all wealth

| Metric | Value |
|--------|-------|
| Converged | 30 of 30 |
| Hit the iteration cap | 0 of 30 |
| Median | 8,060 rounds |
| Minimum | 6,855 rounds |
| Maximum | 9,400 rounds |
| Mean | 8,077 rounds |

**Mean rounds until the ten richest hold half:** 8,077, 95% CI [7,839, 8,315]

![Rounds until the ten richest hold half of all wealth](step3_time_to_half.png)

### Step 4: A remedy

Add a flat wealth tax: after each round of trading, every agent pays a fraction τ of their wealth into a pot that is split equally among all agents. (w = (1 - tau) * w + tau * w.mean().) Sweep τ over 0, 0.001, 0.002, 0.005, 0.01, 0.02 and 0.05. For each, run 30 economies for 10,000 rounds and report the mean Gini with its interval and the top-10 share. Find the smallest τ that keeps the Gini below 0.5 and say how confident you are in that threshold given your intervals.

For each, make a histogram demonstrating the distribution of the sample mean Gini with the interval. Also show the convergence plot. To visualize the smallest tax rate that keeps the Gini below 0.5, plot the Gini Coefficient as a function of the tax rate. Draw a horizontal line at 0.5 and show where that threshold is reached and also show its confidence interval.

To find the smallest tax rate calculate the mean Gini and 95% CI for each tax rate when simulating all 30 economies. See whether the interval contains and crosses 0.5. We want a Gini whose 95% CI entirely remains below 0.5.

### Step 4 Results

#### Mean Gini and top-10 share by tax rate (30 economies, 10,000 rounds each)

| Tax rate τ | Mean Gini | Standard error | Mean top-10 share | Gini below 0.5? |
|------------|-----------|----------------|-------------------|-----------------|
| 0 | 0.9727 | 0.0003 | 55.54% | No |
| 0.001 | 0.6134 | 0.0010 | 8.70% | No |
| 0.002 | 0.5103 | 0.0011 | 5.91% | No |
| 0.005 | 0.3831 | 0.0010 | 3.90% | Yes |
| 0.01 | 0.2975 | 0.0008 | 2.94% | Yes |
| 0.02 | 0.2236 | 0.0007 | 2.33% | Yes |
| 0.05 | 0.1487 | 0.0005 | 1.79% | Yes |

**Mean Gini, 95% confidence intervals**

τ = 0: 0.9727, 95% CI [0.9722, 0.9733]

τ = 0.001: 0.6134, 95% CI [0.6113, 0.6155]

τ = 0.002: 0.5103, 95% CI [0.5081, 0.5125]

τ = 0.005: 0.3831, 95% CI [0.3811, 0.3851]

τ = 0.01: 0.2975, 95% CI [0.2958, 0.2992]

τ = 0.02: 0.2236, 95% CI [0.2221, 0.2250]

τ = 0.05: 0.1487, 95% CI [0.1476, 0.1497]

**Mean top-10 share, 95% confidence intervals**

τ = 0: 55.54%, 95% CI [54.63%, 56.44%]

τ = 0.001: 8.70%, 95% CI [8.52%, 8.87%]

τ = 0.002: 5.91%, 95% CI [5.78%, 6.04%]

τ = 0.005: 3.90%, 95% CI [3.82%, 3.99%]

τ = 0.01: 2.94%, 95% CI [2.91%, 2.98%]

τ = 0.02: 2.33%, 95% CI [2.30%, 2.36%]

τ = 0.05: 1.79%, 95% CI [1.78%, 1.81%]

#### Smallest tax rate that keeps the Gini below 0.5

**Smallest τ on the grid whose whole 95% CI is below 0.5:** τ = 0.005

**Largest τ on the grid whose whole 95% CI is above 0.5:** τ = 0.002

**Interpolated threshold τ\* (mean Gini = 0.5):** 0.0022, 95% range [0.0022, 0.0023]

![Sampling distribution of the mean Gini by tax rate](step4_tax_sampling.png)

![Gini over time by tax rate](step4_gini_convergence.png)

![Mean Gini against the wealth tax rate](step4_gini_vs_tax.png)

### Step 5: A remedy of your own

The flat tax is one idea. Propose one alternative and test it in the same way. Examples of the kind of thing that qualifies: a cap on the stake as a fraction of the richer partner’s wealth; a floor below which an agent cannot lose; a tax that applies only above some wealth level; a rule that pairs agents of similar wealth. Report its effect on the Gini and the top-10 share with intervals, and compare it with the flat tax at a matched level of redistribution (the total amount moved per round), or explain why a match is not possible.

I propose a progressive income tax system as follows:

Bracket 1 (Base / Low Wealth: w < 100): t = 0% (no tax)
Bracket 2 (Middle Wealth: 100 < w < 200): t = 1%
Bracket 3 (High Wealth: w > 200): t = 3%

At each round, a tax is collected based on the person's current bracket.

To compare this with the flat wealth tax in step 4, report the gini, histogram/convergence plot, and top-10 share with intervals the same way. Also, run the progressive tax simulation over 10,000 rounds on 30 economies and calculate the mean of how many dollars get shifted around from richer individuals to poorer individuals after each iteration. Then compare that as a fraction of total economy wealth. This is an approximation of the flat tax-rate equivalent for Step 5 because it demonstrates the effective (average) tax rate in the economy. Compare the resulting Gini Coefficients and Top-10 Shares in both cases.

Also, to determine whether the differences in mean Gini Coefficient and differences in top-10 shares from the two tax policies are statistically significant, draw a histogram of the differences and run a t-test to output the p-values.

### Step 5 Results

#### Progressive tax vs a flat tax at the matched rate (30 economies each, 10,000 rounds)

| Policy | Collected per round (% of total wealth) | Net shifted per round (% of total wealth) | Mean Gini | Mean top-10 share |
|--------|-----------------------------------------|-------------------------------------------|-----------|-------------------|
| No tax (Step 4, τ = 0) | 0% | 0% | 0.9727 | 55.54% |
| Progressive tax (0% / 1% / 3%) | 0.6925% | 0.3750% | 0.2334 | 2.07% |
| Flat tax at matched τ = 0.0069 | 0.6925% | 0.1733% | 0.3408 | 3.40% |

**Effective (flat-equivalent) rate of the progressive tax:** 0.6925% of total wealth per round, 95% CI [0.6923%, 0.6927%], so the matched flat tax is τ = 0.0069

**Net shifted per round, progressive tax:** 0.3750%, 95% CI [0.3749%, 0.3751%]

**Net shifted per round, matched flat tax:** 0.1733%, 95% CI [0.1733%, 0.1734%]

**Mean Gini, progressive tax:** 0.2334, 95% CI [0.2322, 0.2347]

**Mean Gini, matched flat tax:** 0.3408, 95% CI [0.3388, 0.3428]

**Mean top-10 share, progressive tax:** 2.07%, 95% CI [2.06%, 2.08%]

**Mean top-10 share, matched flat tax:** 3.40%, 95% CI [3.33%, 3.46%]

#### Are the differences statistically significant? Welch two-sample t-tests

H0: the progressive and matched flat taxes give the same mean; H1: the means differ (two-sided).

| Measure | Difference (progressive − matched flat) | t | Degrees of freedom | p-value | Significant at 5%? |
|---------|-----------------------------------------|---|--------------------|---------|--------------------|
| Mean Gini | −0.1073 | −92.8 | 48.8 | 1.66 × 10^-56 | Yes |
| Mean top-10 share | −1.33 percentage points | −43.6 | 31.5 | 1.02 × 10^-29 | Yes |

**Difference in mean Gini (progressive − matched flat):** −0.1073, 95% CI [−0.1097, −0.1050]

**Difference in mean top-10 share (progressive − matched flat):** −1.33 percentage points, 95% CI [−1.39, −1.26]

The mean Gini Coefficients and mean top-10 shares are stiatistcally significantly different under the two policies. Since the progressive tax, takes more from you the more that you have, this can be considered more equal because the extra wealth taken from you is redsirtributed to eveyone more equally. This test uses statistical evidence to evaluate the difference in mean outcomes, rather than just looking at the single point estimates.

![Sampling distribution of the mean Gini: progressive vs matched flat tax](step5_tax_sampling.png)

![Gini over time: progressive vs matched flat tax](step5_gini_convergence.png)

![Histograms of the differences in means with Welch t-tests](step5_difference_histograms.png)

### Verifying

Run all verification checks self contained.

You design the checks. Write at least four in project6_verify.py, and plan each one in the journey first: what you test, what you expect, why you expect it, and how the output can fail. Two facts about the model are exact and come from outside your code:

1. Conservation. Total wealth after any number of rounds equals N × w₀ exactly, and no agent’s wealth is ever negative. A simulation that violates either has a bug, whatever its Gini says.

# What is tested:
Test that after any number of trading rounds, the total economy wealth remains strictly equal to w_0 = 100 times N (the number of agents in the economy). Additionally, no single agent can have their wealth drop below 0, since wealth is a cumulative (stock) measure.

# Expected result:
For N = 1,000 agents and w_0 = 100, the total economy wealth must be 1,000 x 100 = 100,000 (within a small precision error). Additionally, min(w) across all iterations >= 0.0 for every person.

This is expected because after each trade, wealth is transferred from the loser to the winner. A loser will give up a fraction of their wealth which will always be less than 1. This ensures that negative wealth is not mathematically possible.

# Pass/Fail:

Pass if total wealth = 100,000 and min(w) >= 0 for all agents. These must hold true across all rounds/trades.

Fail: If either total wealth moves away from 100,000 by more than a tiny precision error or a single agent's wealth drops below 0.

2. The two-agent game has a closed form. With two agents and a fair coin, the expected wealth of each never changes, so the game ends with the poorer agent holding everything with probability equal to their initial share of the total. (Slide 18 in the lecture made this argument for the household; it is the same argument here.) Start two agents at 30 and 70, run the game to the end many times, and your estimate must contain 0.30 in its 95% interval.

# What is tested and expected result:

Start two agents at 30 and 70 and run the game many times until one agent holds all 100 units of wealth. Because the poorer agent only ever loses 10% of their own wealth, their wealth never reaches exactly 0, so a game counts as over once one agent holds all but 10^-9 of the total (this shifts the probability by at most about 10^-9). Play 100,000 games, split evenly across 10 independent seeds (10,000 games each) and pool them. Pooling means the result does not hinge on one random stream: with a single seed, a 95% check fails about 1 time in 20 by design. With p̂ the pooled share of games the poorer agent wins, the 95% CI is:

[p̂ - 1.96(sqrt(p̂ x (1 - p̂)/100,000)), p̂ + 1.96(sqrt(p̂ x (1 - p̂)/100,000))], and p̂ = 0.30

This confidence interval should contain 0.30, because expected wealth of a single individual is not expected to change. We also estimate the probability of the agent's initial share total as 30/(30 + 70) = 30/100 = 0.30. In short, 0.30 should be in this 95% CI.

Since every trade has an expected gain of 0, the poorer agent's average wealth across all the games should stay at 30 (their starting wealth) at every round. I check this at rounds 10, 100 and 1,000: the 95% CI for the poorer agent's average wealth should contain 30 each time.

# Pass/Fail:

Pass: The 95% CI for the pooled estimate includes 0.30, every game ends before the 1,000,000-round cap, and the 95% CI for the poorer agent's average wealth includes 30 at rounds 10, 100 and 1,000

Fail: The CI does not contain 0.30, any game hits the round cap, or the CI for the poorer agent's average wealth does not contain 30 at any of those rounds

3. What happens when f = 0 and t = 1

# What is tested:
Checks that a fraction of 0 results in zero wealth changes after trading because nothing is redistributed from the loser to the winner.

Also checks that setting a flat tax rate of 100% will force perfect equality because the wealth of all individuals will be the same if every time wealth is transferred they are taxed on all of it.

# Expected Result
Under f = 0 or t = 1, the Gini coefficient should be 0 since either no wealth is exchanged or all wealth (100%) is divided equally and we are under a situation of perfect equality.

# Pass/Fail

Pass: f = 0 leaves wealth unchanged and t = 1 sets the wealth of all agents to 100. The Gini is also 0 (within tolerance).

Fail: One of these three statements is false.

4. Test Gini Coefficient On a Known Case

# Expected Result

w = [10,20,30,40]
G = 2(1x10 + 2x20 + 3x30 + 4x40)/(4x100) - (4 + 1)/4 = 600/400 - 500/400 = 100/400 = 0.25

w = [10,10,10,10]
G = 2(1x10 + 2x10 + 3x10 + 4x10)/(4x40) - 5/4 = 200/160 - 5/4  = 1.25 - 1.25 = 0
G = 0

# Pass/Fail

Pass: The Gini coefficient matches both worked out cases

Fail: One of the cases fails. Return which case failed specifically.

5. Do two runs with same seed agree and two runs with different seed disagree?

# What is being tested:
Run 1,000 rounds three times: with seed 42, with seed 42 again, and with seed 43. Does the same seed reproduce the wealth vector exactly, and do seeds 42 and 43 produce different wealth vectors?

# Pass/Fail:

Pass: Seed 42 twice produces identical wealth vectors, and seeds 42 and 43 produce different wealth vectors

Fail: Seed 42 twice produces different wealth vectors, or seeds 42 and 43 produce identical wealth vectors

6. One trade test

# What is expected

If we have W = [30,70] and total wealth is therefore 100, after a trade the outcome is either [33, 67] (poorer person wins), or [27,73] (richer person wins). Total wealth sums to 100 as well. Instead of randomly flipping a coin, impose a winner on the first agent, observe the outcome, and reset and then impose a winner on the second agent and observe the outcome.

# Pass/Fail:

Pass: The first agent winning produces [33,67]. The second agent winning produces [27,73].

Fail: One of these statements is false. If failed, return which trade failed.

### AI Interaction

I did the Planning myself before writing any code. This included the one-round rule, the expected-value argument that every agent's expected wealth stays at 100, my predictions, the pseudocode for the inner and outer loops, the Gini coefficient and top-10 share formulas, and the four-agent hand calculation for Step 1. I then had Claude implement the journey one step at a time. It then tried to build beyond Step 1 and I asked it to remove any code that wasn't needed beyond step 1, because I wanted to ensure step 1 was working correctly before proceeding. I also told it to define the seed once, outside of the loop, so each round draws new numbers instead of restarting the random number generator at each iteration.

When the code output was confusing, I had it reorganize it into labeled tables. Most of my other back-and-forth was about plots such as fewer histogram bins, a log scale on the wealth axis, and dashed lines to represent the 95% confidence intervals instead of shaded bands. I also asked for the confidence-interval coverage plot in Step 3. I wanted to visualize that around 95% of all CI's generated captured the true mean Gini Coefficient.

For Step 5, I designed the progressive tax brackets and the matched effective tax rate comparison myself. I then added the t-tests and the histogram of differences to check and visualize whether the differences were statistically significant. I had Claude copy the results into tables in this journey using markdown formatting.

For the Verification section, I wrote the six checks, the expected results, and the pass/fail conditions myself, and had Claude implement them self-contained in the verification file. The two-agent check failed at first with a single seed and 1,000 games. Instead of changing the seed until it passed, I had Claude run the simulation with eight more seeds to show that the results scattered evenly around 0.30, so the model was correct and that seed could have been unlucky by chance. Finally, because the code took a long time to run, I had Claude make the economies run in parallel across CPU cores. The code still runs slowly, but this sped up the processing.

### Reflection Questions

1. Your prediction against the result. Where did the Gini end up, and where did you say it would? What did you believe about fair trades that turned out to be wrong, or right?

My initial prediction was that the economy would experience a high level of inequality and I estimated a Gini coefficient of 0.95 and predicted that the top-10 richest individuals would hold 90% of all wealth. When running a single economy for 20,000 rounds, the Gini coefficient actually ended up even higher at 0.9852. Surprisingly, the top-10 share reached 73.45%. While my numerical estimates for the top-10 share were a little large, my intuition that over time the poor get poorer and the rich get richer, was correct.

Even with "fair trades" I still knew that a loss to the poorer individual was going to feel like a lot more than it would feel to a richer individual. For example, if we take $10 from a rich person and $10 from a poor person, those $10 represent a higher proportion of the poor person's income and thus, is felt more. Every time an individual loses a trade, the agent's betting capacity decreases. Even though a "fair trade" results in an expected loss in wealth of 0, the expected/average outcome becomes less and less representative of the distribution of wealth in the economy as more trades are made. This "pure luck" ultimately generates a situation where there are a few elites that hold a disproportionate amount of the economy's total wealth.

2. The mean and the distribution. Every agent’s expected wealth is 100 at every round, and the simulation confirms it. Yet after 20,000 rounds the median agent holds almost nothing. Explain, in plain language a non-economist would accept, how both statements can be true, and what this says about reporting an average.

Since total wealth is conserved (wealth is being shifted from person to person), the average wealth of an individual must remain at 100 after each trade. Even when wealth becomes concentrated in the hands of a few individuals, the mean is still 100. As more trades are done, the distribution becomes more and more right skewed, which pulls the mean further away from the median. In other words, the median is going to be far less than the mean after 20,000 runs. In my experiment the median wealth was 1.645 x 10^-20, which means that approximately 50% of individuals held practically nothing. This demonstrates why reporting the mean for a distribution that is skewed (either left or right) is misleading and doesn't represent the "typical" outcome for an individual. Another example of this could be where there are 1,000 individuals in an economy, and 999 of them have $0, while 1 individual has all $100,000. Wealth is conserved and the mean individual wealth is still $100, but this is a case of extreme inequality.

3. The remedy. How small a redistribution rate was enough to change the picture? Was the threshold sharp or gradual? What does the size of that number suggest about the difference between no redistribution and a little?

A tax rate as small as [0.0022, 0.0023] was enough to bring the Gini coefficient just below 0.5. This is a sharp jump from the original Gini Coefficient of [0.9477, 0.9494]. This demonstrates how going from an economy with no redistributive power in place to one that has a small redistributive ability can help a lot in terms of inequality. This is because every time a trade occurs, the wealth being transferred by the loser is slightly smaller and their stake remains slightly higher in future trades. When this effect is compounded into several rounds of trading, we can see a reduction in wealth inequality as demonstrated by the decline in our Gini Coefficient.

4. Your own remedy against the flat tax. Which did more per unit of wealth moved, and what does yours assume that the flat tax does not?

The progressive wealth tax system I implemented had more redistributive power. The mean Gini Coefficient was significantly lower (went from 0.3408 [0.3388, 0.3428] to 0.2334 [0.2322, 0.2347]) and had a p << 0.05 when I ran a t-test on the difference in the mean outcomes. This means that the differences between the policies I observed are unlikely to have occured by chance alone and present stronger evidence that the progressive tax policy is in fact stronger in terms of redistributive power. The share that the top-10 wealthiest individuals hold also saw a statistically significant decrease (from 3.40% to 2.07%, p << 0.05). This progressive tax makes it so that the rich can't stay as rich because we tax them more each time they win a trade. The progressive tax shifts 0.375% of wealth from the rich to the poor which is more compared to 0.173% for the flat tax. The flat tax taxes everyone equally so losses are still felt more by poorer individuals. Under the progressive tax system, losses are felt more proportionally whether the individual is rich or poor.

5. The limits. This model has no production, no saving, no skill, no inheritance, and a coin that is exactly fair. Name one omitted feature that you think would reduce the inequality the model produces and one that would increase it, and say which way you would bet the real economy leans. Then say what more simulation runs could never tell you about that bet.

A feature that could reduce inequality that has been omitted from this model is social insurance policies (like how the US has Social Security, Medicare, Medicaid, etc.). These programs allow poorer individuals to receive more income which can help counteract the losses they may achieve in a trade. A trade in this context can be when the individual has a major health effect that can have a significant loss on them. Public programs, such as Medicare can guarantee better financial security when it comes to health, especially amongst the elderly. In essence, government programs can help alleviate the losses experienced, especially those by poorer individuals.

An omitted feature that may increase/exacerbate inequality is inheritance or the ability to pass wealth onto future generations of families. This results in a situation where people in the next generation are already starting off at a different line. Some could be already starting out poor and are disadvantaged compared to those born rich. This can accelerate inequality because we're already starting from a baseline where everyone is not equal. 

I believe that the real economy tends to lean toward features that increase inequality. In the real world, advantages like inheritance, and having immense wealth can compound over time. Additionally, having more economic power tends to also lead to having more political power (such as in the form of lobbying) which can further exacerbate inequality because certain policies enacted may not be the most beneficial to the "typical" individual. While a simulation cannot tell me if the mathematical rules I established are eocnomically correct, or reflect what is observed in the real world, more simulation runs will only increase the precision of our point estimate. More simulations will not tell you if your point estimate is "good" and accurately reflects the truth.
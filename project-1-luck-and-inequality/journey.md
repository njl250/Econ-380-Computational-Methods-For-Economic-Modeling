## Context

Imagine five people who start with exactly the same amount, and who all face exactly the same fair rule going forward — no one has an advantage, no one has a disadvantage, nothing but chance distinguishes them. After a while, do they end up roughly equal? Or does pure luck alone — with nothing else going on — pull them apart into clear winners and losers?

This is a real and slightly unsettling question. If luck alone can create big differences between people who started identical and played by identical rules, that has something to say about how we should interpret inequality in the real world — how much of it might be luck, dressed up to look like something else.

## Planning

A person is represented by a single number, starting at 10

I will flip a coin to decide "good luck" and "bad luck," heads adds 1, tails subtracts 1

Each person will have 20 rounds of simulation

I will simulate 5 people this way as random walk

Inequality will be defined as the difference between the person's final outcome and their initial outcome.

## Reflection

Running this simulation of a random walk demonstrates how in a world where people start at the same point, face the same decisions, and weight the importance of all decisions the same, pure luck can result in them ending up at different outcomes. This is difficult to answer empirically as it is hard to find two people that start from the same place and face exactly the same decisions. It is also difficult to determine how much of inequality between people can actually be attributed to pure luck. We model each person starting from the same point as a single number (we chose 10, but it could be anything) rather than a string because the number has a value and we can add or subtract something from that value. At first I thought we should introduce some randomness in each iteration from a probability distribution, but distributions are determined by input parameters and really aren't truly random. To better model randomness, flipping a coin and either increasing their value by 1 or decreasing their value by 1, in each iteration, I was able to see how inequality evolved over time. I used 5 people and simulated this randomness 20 times to account for the fact that people face multiple decisions throughout their lives. Results showed that rarely did people end up where they started (at 10) or all end up at the same value. Since each person at each iteration had a 50% chance of increasing their value by 1 and a 50% chance of decreasing their value by 1, discrepancies in values evolved over time.


# Planning

## The agents

**What agents do the six cases need? Read all six cases first. At least one case needs a kind of agent the earlier ones don't.**

Cases 1-3 need Consumer and Producer agents (50, 30, and 10 producers respectively for each case). Cases 4 and 5 need a Monopoly_Firm agent which does not ask "how much quantity should I supply at this price," but rather sets its own price that maximizes its profits and absorbs the costs of the lowest cost firm in the merger. Case 6 uses the Monopoly_Firm class, but it examines the market from a competitive standpoint (where propducers are price-takers instead of price-makers),

**What does each agent carry, and what can it be asked? An agent's data is its attributes; the things it can do are its methods — status and behavior, in the lecture's terms.**

Agent will be the parent class and will have an agent_id that is unique to each agent in the economy. Agent will have three child classes; Consumer and Producer. A Consumer, in addition to inheriting the agent_id from the Agent class, will have attributes for preference (which is drawn from a U(0,1) distribution), budget (drawn from a N(500,100) distribution) and a wtp (budget x preference). A Consumer will also contain a buys_at(price) method that returns True if wtp >= price and False otherwise. A Producer, in addition to inheriting the agent_id from the Agent class, will have a budget (drawn from a U(300,600) distribution), opportunity_cost (drawn from a U(100,200) distribution), and capacity (floor(budget/opportunity_cost)). A Producer will also contain a units_supplied(price) method that returns capacity if price >= opportunity_cost, and 0 otherwise. There will also be a Monopoly_Firm class, which inherits the Producer class since a monopoly firm is a producer, which has attributes for total_budget (defined as the sum of all 10 remaining firms' budgets), min_opportunity_cost (defined as the minimum of the opportunity cost of all 10 firms, since the single firm will face costs based on the least costly firm in the merger), and capacity (floor(budget/opportunity cost)). A Monopoly_Firm will also contain a method calculated_profit(price, market_demand) that returns (price - opportunity cost x (min(capacity, quantity_demanded))) and a method optimal_price(demand curve) that iteratively searches through all possible prices on the market demand curve to find the price that maximizes profit. Since in a monopoly, there is one firm in the market, that single firms "faces" the market demand curve.

**What do your agent types have in common? Whatever two types share is a candidate for a parent class, with each type adding only what makes it different.**

All three child classes of Agent share a unique identifier (agent_id). These individual agents are what make decisions that determines the market. The budget attributes for Consumer and Producer are drawn from different distributions, so I chose not to include this attribute in the parent class.

**A test of your design: Cases 2 through 6 should each be a small change, not a rewrite. If you find yourself rebuilding the market for a later case, come back to this step.**

To ensure Cases 2-6 are small changes from the previous case, I will have a Market class that takes a list of Consumer and a list of Producer (Cases 1-3). Case 4 will pass a list of the Monopoly_Firm objects which have an internal list structure that merges the 10 remaining individual producing firms. Case 5 will simply multiply the Monopoly_Firm object by a constant (I will test this by multiplying by 10, 100, and 1000), re-running, and evaluating the market outcome. Case 6 will call the competitive price-searching algorithm on the Monopoly_Firm outcome.

I will also produce a plot of total surplus as a function of quantity for all six cases to show that the equilibrum quantity maximizes total surplus.

## Case 1: The Original Market

I will implement this algorithm by creating a units_bought(price) method that determines how many individuals will buy at a particular price (aggregate 1's if the buys_at(price) method is True, and 0 for False). I will implement the supply side of the market by using a units_sold(price) method that determines how many individuals will produce at a particular price (aggregate units_sold(price) for all firms in the market). To determine the equilibrium price, I will start at a random price. If the quantity demanded exceeds the quantity supplied (there is a shortage), I will increase the price by {1, 5, 10, and 20} and will evaluate how many iterations are run before convergence. I want to choose the searching algorithm that converges the fastest and will produce a plot to visualize the number of iterations. I will assume that convergence occurs within a tolerance of 1. This is because our individual demand and supply curves utilize discrete quantity amounts and we assume that being within 1 unit of the actual market equilibrium is sufficient. If the search fails, that is it doesn't converge after 1000 iterations, I will throw a "Market-Clearing Error" Exception to prevent the algorithm from crashing my computer and to ensure that the algorithm terminates. If the algorithm does not converge to an equilibrium price, a bar plot showing the number of iterations will say "DNC" for "Did Not Converge."

I also adopt an adaptive algorithm that takes a random step size. If we have a shortage and increase the price to the point where we overshoot the equilibrium, the step-size is halved. This makes us get closer and closer to the equilibrium faster rather than overshooting many times.

```python
CLASS MarketClearingError(Exception):
    """Raised when market fails to clear within tolerance."""
    PASS

CLASS Market:
    INIT(consumers, producers):
        self.consumers = consumers
        self.producers = producers

    METHOD units_bought(price):
        RETURN sum(1 FOR c IN self.consumers IF c.buys_at(price))

    METHOD units_sold(price):
        RETURN sum(p.units_supplied(price) FOR p IN self.producers)

    METHOD find_equilibrium_fixed(initial_price, step_size, max_iter=1000, tol=1):
        price = initial_price
        iterations = 0
        
        WHILE iterations < max_iter:
            iterations += 1
            Qd = self.units_bought(price)
            Qs = self.units_sold(price)
            excess_demand = Qd - Qs
            
            IF abs(excess_demand) <= tol:
                RETURN price, min(Qd, Qs), iterations
                
            IF excess_demand > 0:
                price += step_size
            ELSE:
                price -= step_size
                
        RAISE MarketClearingError(f"Fixed step ({step_size}) failed to converge after {max_iter} iterations.")

    METHOD find_equilibrium_adaptive(initial_price, initial_step=20.0, max_iter=1000, tol=1):
        price = initial_price
        step = initial_step
        iterations = 0
        last_direction = 0
        
        WHILE iterations < max_iter:
            iterations += 1
            Qd = self.units_bought(price)
            Qs = self.units_sold(price)
            excess_demand = Qd - Qs
            
            IF abs(excess_demand) <= tol OR step < 0.01:
                RETURN price, min(Qd, Qs), iterations
                
            current_direction = 1 IF excess_demand > 0 ELSE -1
            
            # Reduce step size if we overshot the equilibrium
            IF last_direction != 0 AND current_direction != last_direction:
                step /= 2.0
                
            price += current_direction * step
            last_direction = current_direction

        RAISE MarketClearingError(f"Adaptive search failed to converge after {max_iter} iterations.")

```

## Case 2: Same As Case 1, But With 30 Sellers

## Case 3: Fewer sellers still: 10

## Case 4: 10 firms merge into one

## Case 5: The monopolist gets richer

## Case 6: The competitive benchmark for Case 5

# The Table

| Case | Price | Quantity | Buyers Participating | Firms Participating | Consumer Surplus | Producer Surplus | Total Welfare | Deadweight Loss |
|---|---|---|---|---|---|---|---|---|
| 1 | $193.01 | 118 | 118 | 48 | $17,900.93 | $5,545.85 | $23,446.78 | $0.00 |
| 2 | $282.30 | 83 | 83 | 30 | $9,098.64 | $12,268.56 | $21,367.20 | $0.00 |
| 3 | $422.44 | 25 | 25 | 10 | $1,559.78 | $6,723.72 | $8,283.50 | $0.00 |
| 4 | $396.36 | 34 | 34 | 1 | $2,339.65 | $8,924.01 | $11,263.67 | $0.00 |
| 5 | $315.07 | 73 | 73 | 1 | $6,573.01 | $13,226.33 | $19,799.33 | $5,974.40 |
| 6 | $133.89 | 147 | 147 | 1 | $25,772.55 | $1.17 | $25,773.73 | $0.00 |

## Case 1 Results
![Case 1 Plot](case1.png)

## Case 2 Results
![Case 2 Plot](case2.png)

## Case 3 Results
![Case 3 Plot](case3.png)

## Case 4 Results
![Case 4 Plot](case4.png)

## Case 5 Results
![Case 5 Plot](case5.png)

## Case 6 Results
![Case 6 Plot](case6.png)

# AI Interaction

Once I planned out the Agent, Consumer, Product, and Monopoly_Market classes and their respective attributes and methods, I was able to have AI implement them in python. I also wanted a separate Market class that would hold onto a set of Consumer and Producer agents to essentially simulate the market clearing mechanisms. I also asked AI to add a class that would throw a MarketClearingError exception if any algorithm failed to converge. I made sure to tell AI that the Market class and MarketClearingError classes are separate from the parent-child structure I created with the Agent, Consumer, Product, and Monopoly_Market classes. This set up the blueprint for how I defined the agents in the following cases. 

I then gave Claude Code the verbal explanation, as well as pseudocode for the searching and adaptive searching algorithms for how to solve for the price in a competitive equilibrium. I focused on the economics, while AI turned the computational problem into python code. Before moving onto case 2, I examined the code for case 1 and made sure the results made sense. I also asked Claude to create a bar chart showing how many iterations each of the different convegence criterion took to terminate the program. I also asked it to create a graph of total surplus as a function of quantity, because I knew that in a competititve equilibrium, total surplus should be maximized at the equilibrium quantity. I told Claude what I wanted my axes to say, the colors I wanted curves to be, the shading of consumer, producer surplus, and DWL on the market graphs. I also told it to draw dashed lines from the equilibrium point to the price and quantity axes. All the AI did was turn these directions into python code. 

I then told Claude for case 2 to remove 20 sellers and repeat the plotting procedures and it did it successfully. The same procedure was applied for case 3. When I reached case 4 where the firms merged, I explained to the AI agent to use the Monopoly_Market class, because we are now dealing with a monopoly. I told AI to ensure that we take the minimum of all individual opportunity costs and that we calculate the total budget as the consolidated firms new budget. I defined the profit equation and told it to search for the price on the demand curve that maximizes these profits. To prove that profit was maximized, I asked Claude to make me a plot of profit as a function of quantity, similar to the directions I gave it for the total surplus as a function of quantity graph in cases 1-3.

For case 5, I multiplied the firms budget by 10 and asked AI to generate the same output with this richer firm. For case 6, I explained how, through the property of inheritance, the Monopoly_Market class inherits all the methods that a Producer has, we can utilize the price searching methods on a monopoly firm, esentially stripping the firm away from its price-setting power, which allows us to determine the competitive benchmark. I asked AI to implement this competitive benchmark by taking advantage of inheritance and the class structure I had provided earlier.

Finally, after looking over all of the code and output to make sure it makes sense and isn't redundant, I gave AI the 5 verification checks (plus an additional verification check of my own), what I would expect a passing result to look like, and asked it to implement them in project3_verify.py. I made it clear to ensure that the comments, before the verification code was run, were clear to demonstrate what the code is doing. I also looked at the verification code myself to make sure it made sense.

# Reflection

## Case 2 Reflection

**What do you observe? Does it make sense? Write your explanation before looking at Case 3.**

I observe that the supply curve "runs out" before we reach the market equilibriym. THis is because our supply curve is constrained by a firm's capacity. Since a firm can't produce more than it is capable of, if the price evaluated at the capacity quantity is below the equilibrium price, the algorithm terminates and the equilibrium quantity is the capacity amount and the equilibrium price is based on the demand curve (consumer's willingness to pay at the capacity quantity). There is still more producer surplus than consumer surplus, which seemed surprising because had the supply not been constrained by capacity, the captured consumer surplus would have been larger. There is still no deadweight loss because this is a competitive equiibrium and constrained by the capacity quantity, total surplus is maximized and resources are allocated to consumers that value the good the most and to producers who can produce/sell the cheapest. Compared to Case 1, the equilibrium quantity is lower and the equilibrium price is higher which is expected since there are fewer suppliers in the market. Total surplus is also lower as a result of this.

## Case 3 Reflection

**Does your explanation from Case 2 still hold? If it does, say why. If it does not, say what changed.**

**Also report, for Cases 1–3: how many producers actually produced, and how many sat out. That number moves in a way worth noticing.**

My explanation from Case 2 still holds. The quantity produced in the market is lower than in Case 2 and Case 1, the equilibrium price is higher. CS, PS, and TS are all lower. DWL is still 0 because we are still in a competitive equilibrium which maximizes total surplus. In Case 1, 48 of the 50 producers produced and 2 state out. In Cases 2 and 3, all producers were producing before we could reach the point where the supply curve and the demand curve intersected, which contrained our equilibrium quantity to be lower than Case 1. The price is determined from the demand curve and a lower equilibrium quantity corresponds to a higher price on the demand curve, which is expected from my results.

## Case 4 Reflection

**How does it choose the price? Report the price it sets, the quantity, and how much of its capacity it actually uses.**

When the 10 firms merge into one, the single firm chooses the price by searching the demand curve and determining where profit is maximized. In economic theory, we know that profit is maximized when marginal revenue equals marginal cost and the monopoly has the power to choose the price at the profit-maximizing quantity based on the demand curve. The firm uses 100% of its capacity because all 34 units are consumed by buyers.

## Compare Cases 3 and 4

**No new simulation. Put the two side by side.**

**What happened to the price? To the quantity? To the number of buyers who transact?**

The price decreased and the quantity increased. This resulted in a higher CS, PS, and total welfare. There is also still no DWL.

**Then explain the economics. Why did merging ten firms into one produce that result? Look at what each of the ten sellers was doing with its budget before the merger, and what the single firm does with the same total budget afterwards. Your answer should explain the mechanism, not just name it.**

THis result is surprising and contradicts the usualy theory about monopolies. Usually, in a monopoly, compared to the competitive benchmark, price increases (price > MC), quantity decreases, CS decreases, PS increases, and TS decreases (there is a DWL).

Before the merger (Case 3), each of the 10 producers were stuck spending their own budget through its own opportunity cost and constrained by its capacity. Since opportunity costs are independent and identically distributed, high cost firms will produce few units.  The combined output produced is 25 units and all 25 units are bought.

After the merger, we pool the 10 individual budgets into a total_budget, but we assign the lowest opportunity cost to this individual firm. Therefore the costs of this firm producing are lower than if 10 individual firms operated independently. The merger consolidates the most efficient of the 10 firms because it produces at the minimum of their individual opportunity costs. Theerefore, we would expect quantity to actually increase, price to actually decrease, and thus CS, PS, and welfare will increase. Since all units sold are being bought, there is no DWL. Total surplus increases by $2,980.17 as a result of a higher equilibrium quantity and a lower equilibrium price.

## Case 5 Reflection

**Reflection: Is everyone better off? Compare consumers, the firm, and the total, against Case 4. Report how much capacity now sits unused, and explain why a profit-maximizing firm would leave it unused.**

Technically, looking at CS, PS, and total welfare everyone is better off in case 5 than in case 4. However, while the quantity increased, and price decreased, capacity in case 5 is only being used at 21%. There are 274 units left unused that are forgone transactions in the market. This generates a massive DWL of $5,974. A profit-maximizing firm has the power to set the price to maximize its profit and can thus charge a price above marginal cost. On the contrary, a perfectly competitive firm takes the price as given and determines the quantity where price is equal to marginal cost. When a Monopoly charges a price above marginal cost (due to facing the downward sloping market demand curve, rather than taking the price as exogenously given), the quantity produced is below the competitive equilibrium and there are forgone transactions. Relative to the competitive benchmark, this would increase producer surplus, but decrease consumer surplus and total surplus, with the difference in the two total surpluses being the DWL generated. In case 4, the firm generated no DWL because it was producing at 100% of its capacity meaning that there are no more units that could possibly be produced.

## Case 6 Reflection

**Reflection: Report the price, the quantity, and the welfare in equilibrium.**

The equilibrium price is $133.89, the equilibrium quantity is 147, the CS is 25,772.55, the PS is 1.17, and the total welfare is $25,773.73. There is also no DWL. Compared to Case 5, total surplus is higher despite PS being lower. Consumer surplus is also much higher and there is no DWL because there are no forgone transactions and the competitive equilibrium is efficient. Additionally, if we look at the plot of total surplus as a function of quantity for cases 5 and 6, the curve is the same, just that in case 6 total surplus is at a maximum.

## Reflection Questions

**What price-search rule did you choose for Case 1, and did it terminate? If you had to change it, what was wrong with the first attempt, and what did the failure look like?**

For Case 1, and for all competitive cases for that metter, I used two different price searching algorithms. Both algorithms relied on the idea that if there is a shortage (quantity demanded exceeds quantity supplied), we should increase the price, and if there is a surplus (quantity supplied exceeds quantity demanded), we should decrease the price. The first algorithm tests changing the price by 1, 5, 10, and 20 and I record a plot of the number of iterations it takes until we are within 1 unit of the equilibrium or until 1,000 iterations are performed, to avoid crashing my computer. This attempt for 1, 5, and 10 did converge, however 20 did not. After 1000 iterations if convergence had not been reached, I threw an exception that stated that the market failed to clear. The better algorithm I added was an adaptive search that would initially move the price up or down by 1. If we had a shortage and increased the price by 1 resulting in us overshooting the equilibrium (the increase now created a surplus), I would decrease the step size in half. Each time we overshoot the equilibrium, the step size will be halved again, and what results is us getting close to the equilibrium really fast. In fact, this algorithm only took 7 iterations to converge in case 1. I think if I had more time to experiment with convergence criterion, I could also try dividing the step-size by 3 or 4, and potentially determine the optimal adaptive search algorithm.

**Across Cases 1, 2 and 3 the number of producers who actually produce changes in a way that is not simply "fewer sellers, fewer producers." What happens, and why?**

Across these cases, the number of producers who actually produced changed because of the firm capacity constraint. In case 1, there were 50 producers, but only 48 actually produced which is an example of a market constraint. Producers are not going to sell if the price, or revenue they earn, falls short of their opportunity costs. In cases 2 and 3, we have fewer producers but none of them sit out of the market, which represents the market being capacity-constrained, rather than being constrained by market demand like in case 1. Going from case 1 to case 2, when we removed 20 producers, this drastically reduced the size of capacity to the point where it fell below what consumers demanded. Now, all of the sudden, the market was constrained by the capacity.

**Merging ten firms into one should be bad for consumers. Was it? Explain the mechanism, and then state the condition under which your explanation would fail — what would have to be different about the merger for consumers to be worse off?**

Merging ten firms into one (case 4) should be bad for consumers, but counterintuitively, it was not. Relative to case 3, price fell from $422.44 to $396.36 and quantity rose from 25 to 34 units. This is becuse of how the firms operate. When the firms were individually participating in the market, they decided to produce at their capacity if price exceeded opportunity cost, and nothing if price fell short. We then defined the merged firm to "absorb" the most efficient costs (lowest opportunity cost of the 10 firms). In essence, the merged firm was facing lower costs than any of the individual 10 firms were when they operated independently. This increased the capacity in the overall market and allowed the monopoly firm to produce more. This lowered the price, increased the quantity and also increased consumer surplus, producer surplus, and total welfare, while still experiencing no DWL. In other words, the "cost-reduction effect" exceeded the "monopoly market-power effect." My explanation would fail if the firm's costs were higher after the merger (the firm did not become more cost efficient), or if the firm became so much more rich after the merger to the point where the "market power effect" exceeded the "cost-reduction effect."

**In Case 4 the monopolist uses all of its capacity. In Case 5 it leaves most of it idle. What changed?**

In case 5, the firm only uses 21% of its capacity because now the "market power effect" exceeds the "cost-reduction effect." When the monopoly becomes richer, its profit maxima are larger and thus the firm can capture some consumer surplus and produce less. Since the profit maximizing quantity is lower than the capacity when the firm is so rich, the firm is incentivized to stop producing. Since the firm faces a downward sloping demand curve and elasticity on a demand curve is not constant, as we move down the demand curve total revenue increases; however, there comes a point where the demand curve is more inelastic and producing more actually causes the firm to loose revenue. When the firm is richer, their capacity is ginormous, but if the firm were to produce at full capacity, they would actually loose revenue in this case. In case 5, capacity is no longer a constraint and monopoly market conditions take over.

**Compare the deadweight loss in Cases 1–4 against Case 5. Welfare falls sharply from Case 1 to Case 3 — yet the deadweight loss in those cases stays at zero. How can total welfare fall without any deadweight loss? What does that tell you about what deadweight loss actually measures, and what it does not?**

While welfare falls in cases 1, 2, and 3, DWL still remains 0 because total surplus is maximized and there are no forgone transactions. Even though, in cases 2 and 3, the capacity constraint dominated market dynamics, all firms were operating at full capacity and it is impossible for the firm to produce more. DWL is 0 because market efficiency didn't change, capacity acting as a constraint changed. Deadweight loss measures how much efficiency is lost because there are some consumers willing and able to purchase the good (their willingness to pay is above marginal cost), but they don't have access to it. By the logic of cases 2 and 3, since we are constrained by capacity, consumers can't get more than what is being produced. This tells us that DWL, while a good measure for overall market inefficiency, is not the best measure from an equity standpoint. If we are constrained by firm capacity in the market, there are still willing to pay consumers left out of the market. Capacity constraints affect the maximum amount of welfare we can achieve in a society, DWL just measures if we are at that maximum or away from it. In Case 4, because the market is opperating at its capacity, the market experiences no DWL. In Case 5, because the firm is not operating at full capacity and at the equilibrium quantity there are still consumers that are willing to pay a price above the marginal cost for that good, but they can't consume it, there is a DWL of $5,974.40. This means that relative to the maximium total welfare that can be achieved if the market were peefectly competitive, the monopoly situation generates a welfare loss of $5,974.40. The maximum welfare that can be attained occurs when the firm no longer has the power to set the price (Case 6). The difference between total welfare in case 6 and in case 5 (25,773.73 - 19,799.33 = 5,974.00) equals the DWL in case 5.

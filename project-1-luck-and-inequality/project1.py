import random

STARTING_AMOUNT = 10  # everyone starts identical, so any spread later is pure luck
NUM_ROUNDS = 20
NUM_PEOPLE = 5


def simulate_person(starting_amount, num_rounds):
    # random walk: one fair coin flip per round, +1 for heads, -1 for tails
    amount = starting_amount
    history = [amount]
    for _ in range(num_rounds):
        if random.choice(["heads", "tails"]) == "heads":
            amount += 1
        else:
            amount -= 1
        history.append(amount)
    return history


def main():
    people = [simulate_person(STARTING_AMOUNT, NUM_ROUNDS) for _ in range(NUM_PEOPLE)]

    for i, history in enumerate(people, start=1):
        # inequality = how far luck alone moved this person from the common starting point
        inequality = history[-1] - STARTING_AMOUNT
        print(f"Person {i}: {history}\n")
        print(f"Person {i} final outcome: {history[-1]}, inequality: {inequality:+d}")


if __name__ == "__main__":
    main()

from project1 import NUM_PEOPLE, NUM_ROUNDS, STARTING_AMOUNT, simulate_person


def test_shape():
    # confirms the loop in simulate_person runs num_rounds times (plus the starting value)
    for _ in range(NUM_PEOPLE):
        history = simulate_person(STARTING_AMOUNT, NUM_ROUNDS)
        assert len(history) == NUM_ROUNDS + 1, "history length should be num_rounds + 1"


def test_step_changes():
    # confirms every round moves the value by exactly one coin flip's worth (+1 or -1)
    for _ in range(NUM_PEOPLE):
        history = simulate_person(STARTING_AMOUNT, NUM_ROUNDS)
        for i in range(1, len(history)):
            step = history[i] - history[i - 1]
            assert step in (1, -1), "each step should change the value by exactly 1"


def test_final_within_bounds():
    # confirms the final value never exceeds what num_rounds of +-1 steps could produce
    min_possible = STARTING_AMOUNT - NUM_ROUNDS
    max_possible = STARTING_AMOUNT + NUM_ROUNDS
    for _ in range(NUM_PEOPLE):
        history = simulate_person(STARTING_AMOUNT, NUM_ROUNDS)
        assert min_possible <= history[-1] <= max_possible, "final value should be within reachable bounds"


if __name__ == "__main__":
    test_shape()
    print(f"Each person's history has exactly NUM_ROUNDS + 1 = {NUM_ROUNDS + 1} values: passed")

    test_step_changes()
    print("Each step in a person's history changes the value by exactly +1 or -1: passed")

    test_final_within_bounds()
    min_possible = STARTING_AMOUNT - NUM_ROUNDS
    max_possible = STARTING_AMOUNT + NUM_ROUNDS
    print(f"Each person's final value falls between {min_possible} and {max_possible}: passed")

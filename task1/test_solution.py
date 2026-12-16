
from task1.solution import solution

# Official assessment examples

def test_peru():
    assert solution(["P>E", "E>R", "R>U"]) == "PERU"


def test_spain():
    assert solution(["I>N", "A>I", "P>A", "S>P"]) == "SPAIN"


def test_hungary():
    rules = ["U>N", "G>A", "R>Y", "H>U", "N>G", "A>R"]
    assert solution(rules) == "HUNGARY"


# Contradictory rules

def test_cycle():
    assert solution(["A>B", "B>A"]) == "IMPOSSIBLE"


def test_two_successors():
    assert solution(["A>B", "A>C"]) == "IMPOSSIBLE"


def test_separate_words():
    assert solution(["A>B", "C>D"]) == "IMPOSSIBLE"


def test_two_predecessors():
    assert solution(["A>C", "B>C"]) == "IMPOSSIBLE"


# Edge cases

def test_duplicate_rules():
    assert solution(["A>B", "A>B"]) == "AB"


def test_empty_rules():
    assert solution([]) == "IMPOSSIBLE"


def test_self_loop():
    assert solution(["A>A"]) == "IMPOSSIBLE"


def test_invalid_rule():
    assert solution(["AB"]) == "IMPOSSIBLE"


def test_invalid_input_type():
    assert solution([123]) == "IMPOSSIBLE"


# Constraint validation

def test_more_than_26_letters():
    rules = [
        f"{chr(65 + i)}>{chr(66 + i)}"
        for i in range(26)
    ]
    assert solution(rules) == "IMPOSSIBLE"

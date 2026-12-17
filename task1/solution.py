
def solution(rules):
    # Store the next and previous letter for each character
    next_letter = {}
    previous_letter = {}
    letters = set()

    # Process every rule
    for rule in rules:
        # Validate the rule format
        if (
            not isinstance(rule, str)
            or len(rule) != 3
            or rule[1] != ">"
            or not rule[0].isascii()
            or not rule[2].isascii()
            or not rule[0].isalpha()
            or not rule[2].isalpha()
            or not rule[0].isupper()
            or not rule[2].isupper()
        ):
            return "IMPOSSIBLE"

        first, second = rule[0], rule[2]

        letters.add(first)
        letters.add(second)

        # Check the maximum number of distinct letters
        if len(letters) > 26:
            return "IMPOSSIBLE"

        # Check for conflicting successors
        if first in next_letter:
            if next_letter[first] != second:
                return "IMPOSSIBLE"
            continue

        # Check for conflicting predecessors
        if second in previous_letter:
            if previous_letter[second] != first:
                return "IMPOSSIBLE"

        # Store the relationship
        next_letter[first] = second
        previous_letter[second] = first

    # Check that there is exactly one starting letter
    starts = [
        letter for letter in letters
        if letter not in previous_letter
    ]

    if len(starts) != 1:
        return "IMPOSSIBLE"

    # Reconstruct the word
    current = starts[0]
    result = []
    visited = set()

    while current not in visited:
        visited.add(current)
        result.append(current)

        if current not in next_letter:
            break

        current = next_letter[current]
    else:
        return "IMPOSSIBLE"

    # Ensure every letter belongs to the same word
    if len(visited) != len(letters):
        return "IMPOSSIBLE"

    return "".join(result)

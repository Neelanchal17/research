#!/usr/bin/env python3
"""
Evaluation script for: SSD Read Operation Behavior

Write operations:
- write(10, "A") -> FTL[10] valid
- write(25, "B") -> FTL[25] valid
- write(10, "C") -> FTL[10] still valid, data is now "C"
- write(50, "D") -> FTL[50] valid
- write(75, "E") -> FTL[75] valid

Read analysis:
1. read(10) - SUCCESS (written)
2. read(20) - FAIL (never written)
3. read(25) - SUCCESS (written)
4. read(30) - FAIL (never written)
5. read(50) - SUCCESS (written)

Results:
- Part A: [1, 3, 5] succeed
- Part B: "C" (most recent write to addr 10)
- Part C: 4 (addresses 10, 25, 50, 75 have valid data)
"""

def evaluate(response: dict) -> dict:
    expected_a = [1, 3, 5]
    expected_b = "C"
    expected_c = 4

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.get('part_a', [])
    if isinstance(part_a, list):
        part_a_sorted = sorted(part_a)
        if part_a_sorted == expected_a:
            score += 1/3
            feedback.append("Part A: Correct - reads 1, 3, 5 succeed (addr 10, 25, 50)")
        else:
            feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a_sorted}")
    else:
        feedback.append(f"Part A: Incorrect format - expected list, got {type(part_a)}")

    # Check part_b
    part_b = response.get('part_b', '').strip().upper()
    if part_b == expected_b:
        score += 1/3
        feedback.append("Part B: Correct - read(10) returns 'C' (most recent write)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.get('part_c')
    if part_c == expected_c:
        score += 1/3
        feedback.append("Part C: Correct - 4 logical addresses have valid data")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    return {
        "score": round(score, 4),
        "feedback": "; ".join(feedback)
    }


if __name__ == "__main__":
    test_response = {"part_a": [1, 3, 5], "part_b": "C", "part_c": 4}
    result = evaluate(test_response)
    print(f"Test result: {result}")

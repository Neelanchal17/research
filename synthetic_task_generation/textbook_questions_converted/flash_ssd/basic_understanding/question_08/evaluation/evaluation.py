#!/usr/bin/env python3
"""
Evaluation script for: Write Amplification and GC Overhead Calculation

Given:
- 100 logical write operations
- GC runs 8 times
- Each GC cycle: 1 block cleaned, 4 live pages copied

Calculations:
Part A: GC copy writes = 8 cycles * 4 pages/cycle = 32 pages

Part B: Physical writes = 100 (logical) + 32 (GC copies) = 132 pages

Part C: WA = 132 / 100 = 1.32

Part D: Block erases = 8 (one per GC cycle)
"""

def evaluate(response: dict) -> dict:
    expected_a = 32    # 8 * 4 = 32 GC copy writes
    expected_b = 132   # 100 + 32 = 132 physical writes
    expected_c = 1.32  # 132 / 100 = 1.32
    expected_d = 8     # 8 block erases

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.get('part_a')
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - 32 GC copy writes (8 cycles * 4 pages)")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.get('part_b')
    if part_b == expected_b:
        score += 0.25
        feedback.append("Part B: Correct - 132 physical writes (100 + 32)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c (allow small floating point tolerance)
    part_c = response.get('part_c')
    if part_c is not None and abs(part_c - expected_c) < 0.01:
        score += 0.25
        feedback.append("Part C: Correct - WA = 1.32")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d
    part_d = response.get('part_d')
    if part_d == expected_d:
        score += 0.25
        feedback.append("Part D: Correct - 8 block erases")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    return {
        "score": round(score, 4),
        "feedback": "; ".join(feedback)
    }


if __name__ == "__main__":
    test_response = {"part_a": 32, "part_b": 132, "part_c": 1.32, "part_d": 8}
    result = evaluate(test_response)
    print(f"Test result: {result}")

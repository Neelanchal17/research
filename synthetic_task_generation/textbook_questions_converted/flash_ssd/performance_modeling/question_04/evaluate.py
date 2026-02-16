#!/usr/bin/env python3
"""
Evaluation script for: SSD Operation Timing Calculation

Constants:
- Read: 10 us
- Program: 40 us
- Erase: 1000 us
- Pages per block: 10

Part A: Workload A (log-structured)
- 50 reads: 50 * 10 = 500 us
- 25 programs: 25 * 40 = 1000 us
- 3 erases: 3 * 1000 = 3000 us
- Total = 500 + 1000 + 3000 = 4500 us

Part B: Overhead per write in Workload B
- 10 reads: 10 * 10 = 100 us
- 1 erase: 1000 us
- 10 programs: 10 * 40 = 400 us
- Per-write overhead = 100 + 1000 + 400 = 1500 us

Part C: Workload B (direct-mapped)
- Initial 50 reads: 50 * 10 = 500 us
- 25 writes with overhead: 25 * 1500 = 37500 us
- Total = 500 + 37500 = 38000 us

Part D: Speedup ratio
- Time_B / Time_A = 38000 / 4500 = 8.44... ~ 8.4
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    expected_a = 4500
    expected_b = 1500
    expected_c = 38000
    expected_d = 8.4

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.part_a
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - 4500 us for log-structured workload")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.part_b
    if part_b == expected_b:
        score += 0.25
        feedback.append("Part B: Correct - 1500 us overhead per direct-mapped write")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.part_c
    if part_c == expected_c:
        score += 0.25
        feedback.append("Part C: Correct - 38000 us for direct-mapped workload")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d (allow tolerance for rounding)
    part_d = response.part_d
    if part_d is not None and abs(part_d - expected_d) < 0.15:
        score += 0.25
        feedback.append(f"Part D: Correct - speedup ratio ~{expected_d}")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    score = round(score, 4)
    passed = score >= 0.5
    return (passed, {"score": score, "feedback": "; ".join(feedback)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(part_a=4500, part_b=1500, part_c=38000, part_d=8.4)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

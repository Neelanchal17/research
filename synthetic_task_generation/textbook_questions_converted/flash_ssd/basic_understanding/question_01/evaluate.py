#!/usr/bin/env python3
"""
Evaluation script for: Log-Structured SSD Address Mapping

Write sequence:
1. write(5) -> physical page 0, FTL[5] = 0
2. write(2) -> physical page 1, FTL[2] = 1
3. write(5) -> physical page 2, FTL[5] = 2, page 0 becomes stale
4. write(7) -> physical page 3, FTL[7] = 3

After all writes:
- Part A: Logical address 5 maps to physical page 2
- Part B: 1 stale page (physical page 0)
- Part C: Next write pointer is at physical page 4
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    expected_a = 2  # Physical page containing current data for logical 5
    expected_b = 1  # Number of stale pages
    expected_c = 4  # Next write pointer position

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.part_a
    if part_a == expected_a:
        score += 1/3
        feedback.append("Part A: Correct - logical address 5 maps to physical page 2")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.part_b
    if part_b == expected_b:
        score += 1/3
        feedback.append("Part B: Correct - 1 stale page (page 0 from first write to logical 5)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.part_c
    if part_c == expected_c:
        score += 1/3
        feedback.append("Part C: Correct - next write pointer at physical page 4")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    score = round(score, 4)
    passed = score >= 0.5
    return (passed, {"score": score, "feedback": "; ".join(feedback)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(part_a=2, part_b=1, part_c=4)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

#!/usr/bin/env python3
"""
Evaluation script for: SSD Garbage Collection Watermarks

Analysis:
Part A: With H = 10 (total blocks), GC triggers only when ALL blocks are full.
        At this point, there's no free block to write the live pages during GC.
        This is a deadlock - GC cannot proceed without a free block to copy to.
        Answer: B (write fails - GC cannot make progress)

Part B: Valid configuration requires H > L, both >= 1, H <= total_blocks
        A) H=5, L=7: Invalid (L > H)
        B) H=8, L=6: Valid (8 > 6, both in range)
        C) H=11, L=9: Invalid (H > total_blocks=10)
        D) H=6, L=6: Invalid (L not < H)
        Answer: B

Part C: GC triggered at 8 blocks in use, L = 5
        After cleaning 3 blocks, blocks in use = 8 - 3 = 5
        This equals L, so GC stops
        Answer: 5

Part D: A block with 0 stale pages (all live) cannot be GC'd usefully.
        Cleaning it would require copying all pages elsewhere and erasing,
        resulting in no net gain. Smart GC avoids such blocks.
        Answer: False
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    expected_a = "B"
    expected_b = "B"
    expected_c = 5
    expected_d = False

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.part_a.upper().strip() if isinstance(response.part_a, str) else str(response.part_a).upper().strip()
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - GC cannot make progress when H equals total blocks")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.part_b.upper().strip() if isinstance(response.part_b, str) else str(response.part_b).upper().strip()
    if part_b == expected_b:
        score += 0.25
        feedback.append("Part B: Correct - H=8, L=6 is valid (H > L and in bounds)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.part_c
    if part_c == expected_c:
        score += 0.25
        feedback.append("Part C: Correct - 5 blocks in use (8 - 3 = 5, equals L)")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d
    part_d = response.part_d
    if part_d == expected_d:
        score += 0.25
        feedback.append("Part D: Correct - cannot GC a block with 0 stale pages (no space gain)")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    score = round(score, 4)
    passed = score >= 0.5
    return (passed, {"score": score, "feedback": "; ".join(feedback)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(part_a="B", part_b="B", part_c=5, part_d=False)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

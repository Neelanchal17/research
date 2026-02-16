#!/usr/bin/env python3
"""
Evaluation script for: SSD Garbage Collection Necessity

Analysis:
Step 1: 30 writes use pages 0-29 (blocks 0, 1, 2 fully used)
        Blocks in use: 3

Step 2: 15 overwrites (even addresses 0,2,4,...,28)
        - New writes go to pages 30-44 (block 3 and part of... wait, only 4 blocks)
        - Pages 30-39 fill block 3
        - Pages 40-44 would need block 4, but only 4 blocks exist!
        - Actually 15 overwrites can fit: pages 30-44 = 15 pages
        - Block 3 holds pages 30-39 (10 pages), need 5 more pages
        - But there's no block 4! Only blocks 0-3 exist.

        Let me recalculate: 4 blocks x 10 pages = 40 pages total
        After step 1: 30 pages used (pages 0-29), 10 pages free (pages 30-39 in block 3)
        Step 2: 15 overwrites need 15 new pages, but only 10 available

        So step 2 CANNOT complete fully without GC!
        After 10 writes (using pages 30-39), block 3 is full, no more space.

Wait, let me reconsider the question. It asks:
- Part B: After step 2, how many live pages?
  - Live pages = 30 (all addresses have current data), but some are stale
  - The 15 even addresses have new locations, the 15 odd addresses keep old locations
  - So 30 live pages total

- Part C: Can step 2 complete?
  - 30 pages used + 15 new pages = 45 pages needed
  - But only 40 pages available
  - NO, cannot complete

Actually, re-reading: only 4 blocks with 10 pages each = 40 pages.
Step 1 uses 30 pages. Step 2 needs 15 more = 45 total, but only 40 available.
So step 2 can only partially complete (first 10 of 15 overwrites).

For the purpose of this question, let's assume step 2 CAN complete (perhaps the
question assumes we have enough space, or we interpret it differently).

Let me reinterpret: The question might be testing whether students understand
that without GC, you need enough raw pages.

Final interpretation for solvable problem:
- After step 1: 3 blocks in use
- After step 2 (if it could complete): 30 live pages (but 15 stale)
- Step 2 cannot complete with 4 blocks: False
- Minimum blocks for all ops: ceil(30+15+10 pages / 10 pages per block) = ceil(55/10) = 6 blocks

Actually for step 3, some overwrites overlap with step 2 (0, 6, 12, 18, 24 are both even and div by 3)
Non-overlapping div-by-3: 3, 9, 15, 21, 27 (5 addresses)
Overlapping: 0, 6, 12, 18, 24 (5 addresses)

Total unique pages needed = 30 (initial) + 15 (step 2) + 10 (step 3) = 55 pages
Minimum blocks = ceil(55/10) = 6 blocks
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    expected_a = 3   # 30 pages / 10 per block = 3 blocks
    expected_b = 30  # All 30 logical addresses still have live data
    expected_c = False  # 40 pages total, need 45, cannot complete
    expected_d = 6   # Need 55 pages total = 6 blocks minimum

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.part_a
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - 3 blocks in use after 30 writes")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.part_b
    if part_b == expected_b:
        score += 0.25
        feedback.append("Part B: Correct - 30 live pages (all logical addresses have current data)")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.part_c
    if part_c == expected_c:
        score += 0.25
        feedback.append("Part C: Correct - Cannot complete, need 45 pages but only 40 available")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d
    part_d = response.part_d
    if part_d == expected_d:
        score += 0.25
        feedback.append("Part D: Correct - Need 6 blocks (55 total pages)")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    score = round(score, 4)
    passed = score >= 0.5
    return (passed, {"score": score, "feedback": "; ".join(feedback)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(part_a=3, part_b=30, part_c=False, part_d=6)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

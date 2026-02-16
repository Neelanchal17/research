#!/usr/bin/env python3
"""
Evaluation script for: Flash Page State Transitions

Operation sequence:
1. write(10): Block 0 erased (all pages E), then page 0 programmed (V)
   States: V E E E
2. write(20): page 1 programmed
   States: V V E E
3. write(10): page 2 programmed (page 0 now stale but still V)
   States: V V V E
4. write(30): page 3 programmed
   States: V V V V

Results:
- Part A: Page 0 state = V (valid, but contains stale data)
- Part B: Page 3 state = V (valid, contains live data for logical 30)
- Part C: 4 pages in Valid state
- Part D: False (page 0 is stale; page 2 has current data for logical 10)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    expected_a = "V"
    expected_b = "V"
    expected_c = 4
    expected_d = False

    score = 0.0
    feedback = []

    # Check part_a
    part_a = response.part_a.upper().strip() if isinstance(response.part_a, str) else str(response.part_a).upper().strip()
    if part_a == expected_a:
        score += 0.25
        feedback.append("Part A: Correct - page 0 is Valid (though stale)")
    else:
        feedback.append(f"Part A: Incorrect - expected {expected_a}, got {part_a}")

    # Check part_b
    part_b = response.part_b.upper().strip() if isinstance(response.part_b, str) else str(response.part_b).upper().strip()
    if part_b == expected_b:
        score += 0.25
        feedback.append("Part B: Correct - page 3 is Valid")
    else:
        feedback.append(f"Part B: Incorrect - expected {expected_b}, got {part_b}")

    # Check part_c
    part_c = response.part_c
    if part_c == expected_c:
        score += 0.25
        feedback.append("Part C: Correct - 4 pages in Valid state")
    else:
        feedback.append(f"Part C: Incorrect - expected {expected_c}, got {part_c}")

    # Check part_d
    part_d = response.part_d
    if part_d == expected_d:
        score += 0.25
        feedback.append("Part D: Correct - page 0 does NOT contain live data (page 2 does)")
    else:
        feedback.append(f"Part D: Incorrect - expected {expected_d}, got {part_d}")

    score = round(score, 4)
    passed = score >= 0.5
    return (passed, {"score": score, "feedback": "; ".join(feedback)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(part_a="V", part_b="V", part_c=4, part_d=False)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

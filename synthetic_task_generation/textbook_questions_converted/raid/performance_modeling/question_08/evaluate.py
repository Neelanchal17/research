#!/usr/bin/env python3
"""
Evaluation script for: RAID Sequential Workload Performance
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for RAID sequential workload performance.

    Configuration: 4 disks, 4KB chunks

    Expected answers:
    Part A (RAID-0 read): N*S = 4*S -> multiplier = 4
    Part B (RAID-4 read): (N-1)*S = 3*S -> multiplier = 3
    Part C (RAID-5 write): (N-1)*S = 3*S -> multiplier = 3
    Part D (min write size): (N-1) * chunk_size = 3 * 4KB = 12KB
    Part E: B (RAID-4 and RAID-5 identical for sequential)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    tolerance = 0.1

    # Part A: RAID-0 read multiplier
    expected_a = 4.0
    actual_a = response.part_a_raid0_read_multiplier
    if actual_a is not None and abs(actual_a - expected_a) <= tolerance:
        score += 1.0
    else:
        feedback.append(f"Part A: Expected 4 (N*S), got {actual_a}")

    # Part B: RAID-4 read multiplier
    expected_b = 3.0
    actual_b = response.part_b_raid4_read_multiplier
    if actual_b is not None and abs(actual_b - expected_b) <= tolerance:
        score += 1.0
    else:
        feedback.append(f"Part B: Expected 3 ((N-1)*S), got {actual_b}")

    # Part C: RAID-5 write multiplier
    expected_c = 3.0
    actual_c = response.part_c_raid5_write_multiplier
    if actual_c is not None and abs(actual_c - expected_c) <= tolerance:
        score += 1.0
    else:
        feedback.append(f"Part C: Expected 3 ((N-1)*S), got {actual_c}")

    # Part D: Minimum write size for full-stripe
    expected_d = 12  # 3 * 4KB
    actual_d = response.part_d_min_write_size_kb
    if actual_d is not None and actual_d == expected_d:
        score += 1.0
    else:
        feedback.append(f"Part D: Expected 12KB ((N-1)*chunk_size), got {actual_d}")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "B":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected B (RAID-4/5 identical for sequential), got {answer_e}")

    final_score = score / max_score
    passed = final_score >= 0.5
    detailed_result = {
        "score": final_score,
        "feedback": "; ".join(feedback) if feedback else "All correct"
    }
    return (passed, detailed_result, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        part_a_raid0_read_multiplier=4.0,
        part_b_raid4_read_multiplier=3.0,
        part_c_raid5_write_multiplier=3.0,
        part_d_min_write_size_kb=12,
        part_e_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

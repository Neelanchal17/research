#!/usr/bin/env python3
"""
Evaluation script for: RAID Random Write Performance and the Small Write Problem
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for RAID random write performance.

    Parameters:
    - 4 disks
    - Seek time: 10ms
    - 100 random writes

    Time per I/O = 10 ms (transfer time negligible)

    Expected answers:
    Part A (RAID-0): 25 writes per disk -> 25 * 10 = 250 ms
    Part B (RAID-1): 50 writes per disk (each write to both mirrors) -> 50 * 10 = 500 ms
    Part C (RAID-4): Parity disk sees 200 I/Os (100 reads + 100 writes) -> 200 * 10 = 2000 ms
    Part D (RAID-5): 100 I/Os per disk (400 total / 4 disks) -> 100 * 10 = 1000 ms
    Part E: C (distributed parity eliminates bottleneck)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    time_per_io = 10  # 10ms seek
    tolerance = 30  # Allow 30ms tolerance

    # Part A: RAID-0
    expected_a = 25 * time_per_io  # 250 ms
    actual_a = response.part_a_raid0_time_ms
    if actual_a is not None and abs(actual_a - expected_a) <= tolerance:
        score += 1.0
    else:
        feedback.append(f"Part A: Expected ~250ms, got {actual_a}")

    # Part B: RAID-1
    expected_b = 50 * time_per_io  # 500 ms
    actual_b = response.part_b_raid1_time_ms
    if actual_b is not None and abs(actual_b - expected_b) <= tolerance:
        score += 1.0
    else:
        feedback.append(f"Part B: Expected ~500ms, got {actual_b}")

    # Part C: RAID-4
    expected_c = 200 * time_per_io  # 2000 ms
    actual_c = response.part_c_raid4_time_ms
    if actual_c is not None and abs(actual_c - expected_c) <= tolerance * 5:  # Wider tolerance for larger value
        score += 1.0
    else:
        feedback.append(f"Part C: Expected ~2000ms, got {actual_c}")

    # Part D: RAID-5
    expected_d = 100 * time_per_io  # 1000 ms
    actual_d = response.part_d_raid5_time_ms
    if actual_d is not None and abs(actual_d - expected_d) <= tolerance * 2:
        score += 1.0
    else:
        feedback.append(f"Part D: Expected ~1000ms, got {actual_d}")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "C":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected C (distributed parity eliminates bottleneck), got {answer_e}")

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
        part_a_raid0_time_ms=250,
        part_b_raid1_time_ms=500,
        part_c_raid4_time_ms=2000,
        part_d_raid5_time_ms=1000,
        part_e_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

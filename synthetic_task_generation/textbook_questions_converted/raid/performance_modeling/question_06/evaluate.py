#!/usr/bin/env python3
"""
Evaluation script for: RAID Performance Scaling with Number of Disks
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for RAID performance scaling.

    Parameters:
    - Seek time: 10ms
    - Transfer time: 0.1ms per block
    - 100 random reads

    Time per I/O = 10.1 ms

    Expected answers:
    Part A (RAID-0, 4 disks): 100/4 = 25 I/Os -> 25 * 10.1 = 252.5 ms
    Part B (RAID-0, 8 disks): 100/8 = 12.5 I/Os -> 12.5 * 10.1 = 126.25 ms
    Part C (RAID-4, 4 disks): 100/3 = 33.33 I/Os -> 33.33 * 10.1 = 336.63 ms
    Part D (RAID-4, 8 disks): 100/7 = 14.29 I/Os -> 14.29 * 10.1 = 144.33 ms
    Part E: B (overhead decreases by half: 25% -> 12.5%)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    time_per_io = 10.1  # 10ms seek + 0.1ms transfer
    tolerance = 10.0  # Allow 10ms tolerance

    # Part A: RAID-0 with 4 disks
    expected_a = (100 / 4) * time_per_io  # 252.5 ms
    actual_a = response.part_a_raid0_4disks_ms
    if actual_a is not None and abs(actual_a - expected_a) <= tolerance:
        score += 1.0
    elif actual_a is not None and abs(actual_a - 250) <= tolerance:
        score += 1.0  # Accept without transfer time
    else:
        feedback.append(f"Part A: Expected ~252.5ms (or ~250ms), got {actual_a}")

    # Part B: RAID-0 with 8 disks
    expected_b = (100 / 8) * time_per_io  # 126.25 ms
    actual_b = response.part_b_raid0_8disks_ms
    if actual_b is not None and abs(actual_b - expected_b) <= tolerance:
        score += 1.0
    elif actual_b is not None and abs(actual_b - 125) <= tolerance:
        score += 1.0  # Accept without transfer time
    else:
        feedback.append(f"Part B: Expected ~126.25ms (or ~125ms), got {actual_b}")

    # Part C: RAID-4 with 4 disks (3 data disks)
    expected_c = (100 / 3) * time_per_io  # 336.63 ms
    actual_c = response.part_c_raid4_4disks_ms
    if actual_c is not None and abs(actual_c - expected_c) <= tolerance:
        score += 1.0
    elif actual_c is not None and abs(actual_c - 333.33) <= tolerance:
        score += 1.0  # Accept without transfer time
    elif actual_c is not None and abs(actual_c - 340) <= tolerance:
        score += 1.0  # Accept ceil
    else:
        feedback.append(f"Part C: Expected ~336.63ms (or ~333ms), got {actual_c}")

    # Part D: RAID-4 with 8 disks (7 data disks)
    expected_d = (100 / 7) * time_per_io  # 144.33 ms
    actual_d = response.part_d_raid4_8disks_ms
    if actual_d is not None and abs(actual_d - expected_d) <= tolerance:
        score += 1.0
    elif actual_d is not None and abs(actual_d - 142.86) <= tolerance:
        score += 1.0  # Accept without transfer time
    elif actual_d is not None and abs(actual_d - 150) <= tolerance:
        score += 1.0  # Accept rounded
    else:
        feedback.append(f"Part D: Expected ~144.33ms (or ~143ms), got {actual_d}")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "B":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected B (overhead halves: 25% to 12.5%), got {answer_e}")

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
        part_a_raid0_4disks_ms=252.5,
        part_b_raid0_8disks_ms=126.25,
        part_c_raid4_4disks_ms=336.63,
        part_d_raid4_8disks_ms=144.33,
        part_e_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

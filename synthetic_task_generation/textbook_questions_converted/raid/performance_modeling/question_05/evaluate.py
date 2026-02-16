#!/usr/bin/env python3
"""
Evaluation script for: RAID Performance Estimation for Random Reads
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for RAID random read performance estimation.

    Parameters:
    - 4 disks
    - Seek time: 10ms
    - Transfer time: 0.1ms per block
    - 100 random reads

    Time per I/O = 10 + 0.1 = 10.1 ms

    Expected answers:
    Part A (RAID-0): 100/4 = 25 I/Os per disk -> 25 * 10.1 = 252.5 ms
    Part B (RAID-1): 100/4 = 25 I/Os per disk -> 25 * 10.1 = 252.5 ms
    Part C (RAID-4): 100/3 = 33.33 I/Os per disk -> 34 * 10.1 = 343.4 ms (ceil) or 33.33 * 10.1 = 336.63 ms
    Part D (RAID-5): 100/4 = 25 I/Os per disk -> 25 * 10.1 = 252.5 ms
    Part E: C (RAID-4 is worst)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    time_per_io = 10.1  # 10ms seek + 0.1ms transfer
    tolerance = 5.0  # Allow 5ms tolerance

    # Part A: RAID-0
    expected_a = 25 * time_per_io  # 252.5 ms
    actual_a = response.part_a_raid0_time_ms
    if actual_a is not None and abs(actual_a - expected_a) <= tolerance:
        score += 1.0
    else:
        # Also accept 250ms (ignoring transfer time)
        if actual_a is not None and abs(actual_a - 250) <= tolerance:
            score += 1.0
        else:
            feedback.append(f"Part A: Expected ~252.5ms (or ~250ms), got {actual_a}")

    # Part B: RAID-1
    expected_b = 25 * time_per_io  # 252.5 ms
    actual_b = response.part_b_raid1_time_ms
    if actual_b is not None and abs(actual_b - expected_b) <= tolerance:
        score += 1.0
    else:
        if actual_b is not None and abs(actual_b - 250) <= tolerance:
            score += 1.0
        else:
            feedback.append(f"Part B: Expected ~252.5ms (or ~250ms), got {actual_b}")

    # Part C: RAID-4 (only 3 data disks)
    # 100/3 = 33.33, so either ceil(33.33)*10.1 = 343.4 or 33.33*10.1 = 336.63
    expected_c_low = 33.33 * time_per_io  # ~336.6 ms
    expected_c_high = 34 * time_per_io  # ~343.4 ms
    actual_c = response.part_c_raid4_time_ms
    if actual_c is not None:
        if abs(actual_c - expected_c_low) <= tolerance or abs(actual_c - expected_c_high) <= tolerance:
            score += 1.0
        elif abs(actual_c - 330) <= tolerance or abs(actual_c - 340) <= tolerance:
            score += 1.0  # Accept rounded values
        else:
            feedback.append(f"Part C: Expected ~336-343ms (or ~330-340ms), got {actual_c}")
    else:
        feedback.append(f"Part C: Expected ~336-343ms, got {actual_c}")

    # Part D: RAID-5
    expected_d = 25 * time_per_io  # 252.5 ms
    actual_d = response.part_d_raid5_time_ms
    if actual_d is not None and abs(actual_d - expected_d) <= tolerance:
        score += 1.0
    else:
        if actual_d is not None and abs(actual_d - 250) <= tolerance:
            score += 1.0
        else:
            feedback.append(f"Part D: Expected ~252.5ms (or ~250ms), got {actual_d}")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "C":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected C (RAID-4 has worst read performance), got {answer_e}")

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
        part_a_raid0_time_ms=252.5,
        part_b_raid1_time_ms=252.5,
        part_c_raid4_time_ms=336.63,
        part_d_raid5_time_ms=252.5,
        part_e_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

    # Test with rounded answers
    test_response2 = Response_structure(
        part_a_raid0_time_ms=250,
        part_b_raid1_time_ms=250,
        part_c_raid4_time_ms=330,
        part_d_raid5_time_ms=250,
        part_e_answer="C"
    )
    result2 = evaluate_llm_response(test_response2)
    print(f"Test result (rounded): {result2}")

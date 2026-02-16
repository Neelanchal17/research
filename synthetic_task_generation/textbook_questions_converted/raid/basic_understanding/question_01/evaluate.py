#!/usr/bin/env python3
"""
Evaluation script for: RAID Block Mapping Calculations
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for RAID block mapping calculations.

    Expected answers:
    Part A (RAID-0, 4 disks, block 10):
        - Disk = 10 % 4 = 2
        - Offset = 10 // 4 = 2

    Part B (RAID-4, 4 disks, block 10):
        - Data disk = 10 % 3 = 1
        - Offset = 10 // 3 = 3
        - Parity is always on disk 3

    Part C (RAID-5 LA, stripe 1):
        - Parity on disk 2
        - Data on disks 0, 1, 3

    Part D:
        - Answer is B (distributed parity avoids bottleneck)
    """
    score = 0.0
    max_score = 8.0
    feedback = []

    # Part A: RAID-0 disk calculation
    if response.part_a_disk == 2:
        score += 1.0
    else:
        feedback.append(f"Part A disk: Expected 2 (10 % 4), got {response.part_a_disk}")

    # Part A: RAID-0 offset calculation
    if response.part_a_offset == 2:
        score += 1.0
    else:
        feedback.append(f"Part A offset: Expected 2 (10 // 4), got {response.part_a_offset}")

    # Part B: RAID-4 data disk calculation
    if response.part_b_disk == 1:
        score += 1.0
    else:
        feedback.append(f"Part B disk: Expected 1 (10 % 3), got {response.part_b_disk}")

    # Part B: RAID-4 offset calculation
    if response.part_b_offset == 3:
        score += 1.0
    else:
        feedback.append(f"Part B offset: Expected 3 (10 // 3), got {response.part_b_offset}")

    # Part B: RAID-4 parity disk
    if response.part_b_parity_disk == 3:
        score += 1.0
    else:
        feedback.append(f"Part B parity disk: Expected 3 (always last disk), got {response.part_b_parity_disk}")

    # Part C: RAID-5 LA data disks
    data_disks_str = response.part_c_data_disks
    try:
        data_disks = set(int(x.strip()) for x in data_disks_str.split(",") if x.strip())
        expected_data_disks = {0, 1, 3}
        if data_disks == expected_data_disks:
            score += 1.0
        else:
            feedback.append(f"Part C data disks: Expected {{0, 1, 3}}, got {data_disks}")
    except (ValueError, AttributeError):
        feedback.append(f"Part C data disks: Invalid format, got {data_disks_str}")

    # Part C: RAID-5 LA parity disk
    if response.part_c_parity_disk == 2:
        score += 1.0
    else:
        feedback.append(f"Part C parity disk: Expected 2, got {response.part_c_parity_disk}")

    # Part D: Multiple choice
    answer_d = response.part_d_answer.strip().upper() if response.part_d_answer else ""
    if answer_d == "B":
        score += 1.0
    else:
        feedback.append(f"Part D: Expected B (distributed parity avoids bottleneck), got {answer_d}")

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
        part_a_disk=2,
        part_a_offset=2,
        part_b_disk=1,
        part_b_offset=3,
        part_b_parity_disk=3,
        part_c_data_disks="0,1,3",
        part_c_parity_disk=2,
        part_d_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

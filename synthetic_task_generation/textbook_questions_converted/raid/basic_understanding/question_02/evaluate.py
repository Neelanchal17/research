#!/usr/bin/env python3
"""
Evaluation script for: Effect of Chunk Size on RAID Mappings
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for chunk size effects on RAID mappings.

    Expected answers:
    Part A (4KB chunks, block 13):
        - Chunk number = 13 / 1 = 13
        - Disk = 13 % 4 = 1

    Part B (16KB = 4 blocks chunk, block 13):
        - Chunk number = 13 / 4 = 3
        - Disk = 3 % 4 = 3

    Part C (64KB read, 4KB chunks):
        - 16 blocks span all 4 disks (blocks distributed round-robin)

    Part D (64KB read, 64KB = 16 blocks chunks):
        - All 16 blocks in one chunk, goes to 1 disk

    Part E:
        - Answer is C (smaller chunks increase parallelism but may increase overhead)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    # Part A: 4KB chunks
    if response.part_a_disk == 1:
        score += 1.0
    else:
        feedback.append(f"Part A: Expected 1 (13 % 4), got {response.part_a_disk}")

    # Part B: 16KB chunks
    if response.part_b_disk == 3:
        score += 1.0
    else:
        feedback.append(f"Part B: Expected 3 (chunk 3 = 13/4, disk = 3%4), got {response.part_b_disk}")

    # Part C: Number of disks with 4KB chunks
    if response.part_c_num_disks == 4:
        score += 1.0
    else:
        feedback.append(f"Part C: Expected 4 (all disks involved), got {response.part_c_num_disks}")

    # Part D: Number of disks with 64KB chunks
    if response.part_d_num_disks == 1:
        score += 1.0
    else:
        feedback.append(f"Part D: Expected 1 (all data in one chunk), got {response.part_d_num_disks}")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "C":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected C (parallelism vs overhead tradeoff), got {answer_e}")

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
        part_a_disk=1,
        part_b_disk=3,
        part_c_num_disks=4,
        part_d_num_disks=1,
        part_e_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

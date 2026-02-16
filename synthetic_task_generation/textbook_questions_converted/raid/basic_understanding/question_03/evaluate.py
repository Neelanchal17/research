#!/usr/bin/env python3
"""
Evaluation script for: Reverse RAID Mapping: Physical to Logical
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for reverse RAID mapping.

    Expected answers:
    Part A (RAID-0, disk 2, offset 5):
        - logical_block = offset * num_disks + disk = 5 * 4 + 2 = 22

    Part B (RAID-0, disk 0, offset 3):
        - logical_block = 3 * 4 + 0 = 12

    Part C (writes to both disk 0 and disk 1):
        - This is a write (both mirrors updated)

    Part D (single read from disk 2):
        - This is a read (only one mirror accessed)

    Part E:
        - Answer is C (parity disk involvement indicates write in RAID-4)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    # Part A: RAID-0 reverse mapping
    if response.part_a_logical_block == 22:
        score += 1.0
    else:
        feedback.append(f"Part A: Expected 22 (5*4+2), got {response.part_a_logical_block}")

    # Part B: RAID-0 reverse mapping
    if response.part_b_logical_block == 12:
        score += 1.0
    else:
        feedback.append(f"Part B: Expected 12 (3*4+0), got {response.part_b_logical_block}")

    # Part C: RAID-1 write detection
    operation_c = response.part_c_operation.strip().lower() if response.part_c_operation else ""
    if operation_c == "write":
        score += 1.0
    else:
        feedback.append(f"Part C: Expected 'write' (both mirrors updated), got '{operation_c}'")

    # Part D: RAID-1 read detection
    operation_d = response.part_d_operation.strip().lower() if response.part_d_operation else ""
    if operation_d == "read":
        score += 1.0
    else:
        feedback.append(f"Part D: Expected 'read' (single mirror accessed), got '{operation_d}'")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "C":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected C (parity disk involved in writes), got {answer_e}")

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
        part_a_logical_block=22,
        part_b_logical_block=12,
        part_c_operation="write",
        part_d_operation="read",
        part_e_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

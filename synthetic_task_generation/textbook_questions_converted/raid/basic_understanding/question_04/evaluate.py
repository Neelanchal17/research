#!/usr/bin/env python3
"""
Evaluation script for: Request Size Effects and Full-Stripe Writes in RAID
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for request size effects on RAID.

    Expected answers:
    Part A (stripe data size):
        - (4 - 1) * 4KB = 12KB

    Part B (4KB write I/Os):
        - Read-modify-write: 2 reads + 2 writes = 4 I/Os

    Part C (12KB full-stripe write):
        - Full-stripe write: 4 writes (3 data + 1 parity), no reads needed

    Part D (minimum write size for full-stripe):
        - 12KB (stripe data size)

    Part E:
        - Answer is B (sequential with full-stripe writes)
    """
    score = 0.0
    max_score = 5.0
    feedback = []

    # Part A: Stripe data size
    if response.part_a_stripe_size_kb == 12:
        score += 1.0
    else:
        feedback.append(f"Part A: Expected 12 ((4-1)*4), got {response.part_a_stripe_size_kb}")

    # Part B: Partial write I/O count
    if response.part_b_io_operations == 4:
        score += 1.0
    else:
        feedback.append(f"Part B: Expected 4 (2 reads + 2 writes), got {response.part_b_io_operations}")

    # Part C: Full-stripe write I/O count
    if response.part_c_io_operations == 4:
        score += 1.0
    else:
        feedback.append(f"Part C: Expected 4 (4 writes, no reads), got {response.part_c_io_operations}")

    # Part D: Minimum write size for full-stripe
    if response.part_d_min_write_size_kb == 12:
        score += 1.0
    else:
        feedback.append(f"Part D: Expected 12KB (stripe data size), got {response.part_d_min_write_size_kb}")

    # Part E: Multiple choice
    answer_e = response.part_e_answer.strip().upper() if response.part_e_answer else ""
    if answer_e == "B":
        score += 1.0
    else:
        feedback.append(f"Part E: Expected B (sequential with full-stripe writes), got {answer_e}")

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
        part_a_stripe_size_kb=12,
        part_b_io_operations=4,
        part_c_io_operations=4,
        part_d_min_write_size_kb=12,
        part_e_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

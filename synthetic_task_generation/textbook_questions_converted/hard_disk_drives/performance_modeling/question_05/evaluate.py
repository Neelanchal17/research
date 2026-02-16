import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for SATF vs SSTF scheduling comparison.

    Correct answers:
    - Part A: "same" - For this specific workload (7, 30, 8), both SSTF and SATF
      produce the same order (7 -> 8 -> 30) because blocks 7 and 8 are on the
      same track, so both policies choose them before seeking to block 30.

    - Part B: "7,8,30" - SSTF chooses block 8 after block 7 (same track) before
      block 30 (different track)

    - Part C: B - SATF outperforms SSTF when requests are on different tracks and
      one block on a farther track has a better rotational position. In this case,
      the small extra seek time is outweighed by reduced rotation time.

    - Part D: B - With very fast seeks, rotation time dominates total access time,
      so SATF's rotation-aware scheduling becomes more important.
    """
    score = 0.0
    total_parts = 4

    # Part A: Should be "same"
    if response.part_a_same_or_different.strip().lower() == "same":
        score += 1.0

    # Part B: Should be "7,8,30"
    order = response.part_b_sstf_order.strip().replace(" ", "")
    if order == "7,8,30":
        score += 1.0

    # Part C: Should be B
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: Should be B
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_same_or_different="same",
        part_b_sstf_order="7,8,30",
        part_c_answer="B",
        part_d_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

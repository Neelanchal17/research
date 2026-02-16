import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for greedy vs optimal scheduling questions.

    Correct answers:
    - Part A: D - Finding the optimal schedule requires considering all n!
      possible orderings (permutations) of the n requests.

    - Part B: B - The optimal order is 7 -> 8 -> 15 because blocks 7 and 8 are
      adjacent on the same track (sequential read with no rotation wait),
      then seek to block 15. Any other order would require unnecessary seeks
      or rotation waits.

    - Part C: B - Greedy algorithms are used because they are computationally
      efficient (O(n) or O(n^2)) and perform well enough for most real-world
      workloads. Finding the optimal solution is NP-hard (factorial complexity).

    - Part D: C - SCAN (also called the Elevator algorithm) moves the head in
      one direction across tracks, then reverses, like an elevator. This provides
      a balance between performance and fairness.
    """
    score = 0.0
    total_parts = 4

    # Part A: Should be D
    if response.part_a_answer.strip().upper() == "D":
        score += 1.0

    # Part B: Should be B
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Should be B
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: Should be C
    if response.part_d_answer.strip().upper() == "C":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(
        part_a_answer="D",
        part_b_answer="B",
        part_c_answer="B",
        part_d_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

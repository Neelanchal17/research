import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for scheduling window size effects.

    Correct answers:
    - Part A: C - When window=1, all policies see only one request, so they all
      produce identical results. There's nothing to optimize.

    - Part B: B - Research and practice show that a window of 8-16 requests
      captures most of the scheduling benefit for random workloads. Larger
      windows have diminishing returns.

    - Part C: C - SATA NCQ (Native Command Queuing) supports up to 32 commands
      in the queue. This is a well-known specification.

    - Part D: C - Increasing from 8 to 800 provides minimal additional improvement
      due to diminishing returns. Most nearby optimization opportunities are
      captured within the first 8-16 requests.
    """
    score = 0.0
    total_parts = 4

    # Part A: Should be C
    if response.part_a_answer.strip().upper() == "C":
        score += 1.0

    # Part B: Should be B
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Should be C
    if response.part_c_answer.strip().upper() == "C":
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
        part_a_answer="C",
        part_b_answer="B",
        part_c_answer="C",
        part_d_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

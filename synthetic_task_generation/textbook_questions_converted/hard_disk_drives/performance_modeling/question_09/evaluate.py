import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for starvation and BSATF questions.

    Correct answers:
    - Part A: B - SATF can cause indefinite starvation because it always picks
      the request with the shortest access time. If new, better-positioned
      requests keep arriving, older requests may never be serviced.

    - Part B: B - BSATF prevents starvation by completing all requests in the
      current window before examining new requests. This bounds the maximum
      waiting time.

    - Part C: C - For maximum throughput with no fairness concerns, SATF with a
      large window provides the best performance by having the most optimization
      opportunities.

    - Part D: B - Aging is a general technique that gradually increases the
      priority of waiting requests over time, combining good average performance
      with starvation prevention.
    """
    score = 0.0
    total_parts = 4

    # Part A: Should be B
    if response.part_a_answer.strip().upper() == "B":
        score += 1.0

    # Part B: Should be B
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Should be C
    if response.part_c_answer.strip().upper() == "C":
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
        part_a_answer="B",
        part_b_answer="B",
        part_c_answer="C",
        part_d_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

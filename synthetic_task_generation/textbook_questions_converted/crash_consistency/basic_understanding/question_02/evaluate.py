import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the reference count corruption question.

    Correct answers:
    - Part A: B (reference count is 0 but should be 1 since directory entry (c,3) points to it)
    - Part B: B (traverse directories and count actual references, compare with stored refcount)
    - Part C: B (update the reference count to 1 to match actual references)
    - Part D: A (True - with refcount 0, operations might incorrectly free the inode)
    """
    score = 0.0
    total_parts = 4

    # Part A: The inconsistency is refcount too low
    if response.part_a_answer.strip().upper() == "B":
        score += 1.0

    # Part B: Detection method
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Repair action
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: True/False about consequences
    if response.part_d_answer.strip().upper() == "A":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

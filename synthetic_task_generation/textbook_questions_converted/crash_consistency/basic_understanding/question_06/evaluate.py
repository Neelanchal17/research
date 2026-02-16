import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the directory entry name corruption question.

    Analysis:
    - Name corruption only affects the namespace (how we access files)
    - The inode pointer (6) is still valid
    - The file data at inode 6 is intact
    - Names are NOT stored redundantly - no automatic recovery possible

    Correct answers:
    - Part A: C (the original name is lost, but data/metadata are intact)
    - Part B: C (names are not stored redundantly)
    - Part C: C (file data at inode 6 is intact)
    - Part D: B (rename to something generic for manual review)
    """
    score = 0.0
    total_parts = 4

    # Part A: What is lost
    if response.part_a_answer.strip().upper() == "C":
        score += 1.0

    # Part B: Can name be automatically recovered
    if response.part_b_answer.strip().upper() == "C":
        score += 1.0

    # Part C: What does valid inode pointer mean
    if response.part_c_answer.strip().upper() == "C":
        score += 1.0

    # Part D: Best repair strategy
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

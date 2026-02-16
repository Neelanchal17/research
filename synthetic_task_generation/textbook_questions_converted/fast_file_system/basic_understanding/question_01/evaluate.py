#!/usr/bin/env python3
"""
Evaluation script for: FFS Large File Exception Analysis with L=4

Reference answers:
- Question 1: D (10 groups) - 40 blocks / 4 blocks per group = 10 groups
- Question 2: 4 blocks per group (the L value)
- Question 3: B (prevent large file from filling single group, preserve locality)
- Question 4: 4 blocks in group 0
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of FFS large file exception with L=4."""
    score = 0.0
    max_score = 4.0
    feedback = []

    # Question 1: Number of groups (should be D = 10 groups)
    if response.question_1_answer == "D":
        score += 1.0
        feedback.append("Q1: Correct - 40 blocks with L=4 uses all 10 groups (40/4=10)")
    else:
        feedback.append(f"Q1: Incorrect - Answer is D (10 groups). With L=4, 40 blocks are distributed as 4 blocks per group across 10 groups.")

    # Question 2: Blocks per group (should be 4)
    if response.question_2_answer == 4:
        score += 1.0
        feedback.append("Q2: Correct - L=4 means 4 blocks per group before moving")
    else:
        feedback.append(f"Q2: Incorrect - Answer is 4. The L parameter directly specifies how many blocks to place in each group.")

    # Question 3: Purpose of large file exception (should be B)
    if response.question_3_answer == "B":
        score += 1.0
        feedback.append("Q3: Correct - Large file exception prevents one file from monopolizing a cylinder group")
    else:
        feedback.append(f"Q3: Incorrect - Answer is B. The large file exception preserves locality for other files by spreading large files across groups.")

    # Question 4: Blocks in group 0 (should be 4)
    if response.question_4_answer == 4:
        score += 1.0
        feedback.append("Q4: Correct - Group 0 gets 4 data blocks (the first L blocks)")
    else:
        feedback.append(f"Q4: Incorrect - Answer is 4. With L=4, group 0 receives exactly 4 data blocks before allocation moves to group 1.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="D",
        question_2_answer=4,
        question_3_answer="B",
        question_4_answer=4
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

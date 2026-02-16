#!/usr/bin/env python3
"""
Evaluation script for: FFS Large File Exception Analysis with L=30

Reference answers:
- Question 1: 2 groups (30 blocks in group 0, 10 blocks in group 1)
- Question 2: 30 blocks in group 0
- Question 3: 10 blocks in group 1 (remaining 40-30=10)
- Question 4: B (concentrated in fewer groups, better for sequential reads)
- Question 5: False (40 blocks > 30, so needs 2 groups)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of FFS large file exception with L=30."""
    score = 0.0
    max_score = 5.0
    feedback = []

    # Question 1: Number of groups (should be 2)
    if response.question_1_answer == 2:
        score += 1.0
        feedback.append("Q1: Correct - 40 blocks with L=30 uses 2 groups (30 + 10)")
    else:
        feedback.append(f"Q1: Incorrect - Answer is 2. With L=30, group 0 gets 30 blocks, group 1 gets the remaining 10.")

    # Question 2: Blocks in group 0 (should be 30)
    if response.question_2_answer == 30:
        score += 1.0
        feedback.append("Q2: Correct - Group 0 gets 30 blocks (the L value)")
    else:
        feedback.append(f"Q2: Incorrect - Answer is 30. With L=30, group 0 receives exactly 30 blocks before allocation moves to group 1.")

    # Question 3: Blocks in group 1 (should be 10)
    if response.question_3_answer == 10:
        score += 1.0
        feedback.append("Q3: Correct - Group 1 gets 10 blocks (40 - 30 = 10)")
    else:
        feedback.append(f"Q3: Incorrect - Answer is 10. The remaining 40-30=10 blocks go to group 1.")

    # Question 4: Comparison with L=4 (should be B)
    if response.question_4_answer == "B":
        score += 1.0
        feedback.append("Q4: Correct - L=30 concentrates the file in fewer groups, better for sequential reads")
    else:
        feedback.append(f"Q4: Incorrect - Answer is B. Higher L values keep files more concentrated, which improves sequential read performance but uses more space in fewer groups.")

    # Question 5: True/False (should be False)
    if response.question_5_answer == False:
        score += 1.0
        feedback.append("Q5: Correct - 40 blocks cannot fit in one group with L=30 (40 > 30)")
    else:
        feedback.append(f"Q5: Incorrect - Answer is False. With 40 blocks and L=30, the file needs 2 groups (30 + 10).")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer=2,
        question_2_answer=30,
        question_3_answer=10,
        question_4_answer="B",
        question_5_answer=False
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

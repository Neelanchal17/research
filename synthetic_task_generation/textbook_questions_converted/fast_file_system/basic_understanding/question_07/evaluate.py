#!/usr/bin/env python3
"""
Evaluation script for: FFS Directory Placement Policy with -A Flag

Reference answers:
- Question 1: B (considers pairs of consecutive groups)
- Question 2: 33 (81 - 48.33 ≈ 32.67, rounds to 33)
- Question 3: C (overflow goes to adjacent group in same pair)
- Question 4: True (directories spread but related files in consecutive groups)
- Question 5: B (balances spreading while maintaining locality)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of -A flag impact."""
    score = 0.0
    max_score = 5.0
    feedback = []

    # Question 1: What -A 2 changes (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - -A 2 considers pairs of consecutive groups for placement")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. With -A 2, the allocator looks at groups in pairs (0-1, 2-3, etc.) instead of individually.")

    # Question 2: Decrease in average dirspan (should be 33)
    # 81.00 - 48.33 = 32.67, rounds to 33
    if response.question_2_answer == 33 or response.question_2_answer == 32:
        score += 1.0
        feedback.append("Q2: Correct - Average dirspan decreased by approximately 33 points (81 - 48.33)")
    else:
        feedback.append(f"Q2: Incorrect - Answer is 33 (or 32). The average dirspan dropped from 81.00 to 48.33, a decrease of about 32.67 points.")

    # Question 3: Why -A 2 improves dirspan (should be C)
    if response.question_3_answer == "C":
        score += 1.0
        feedback.append("Q3: Correct - Overflow goes to adjacent group in the same pair, reducing scatter")
    else:
        feedback.append(f"Q3: Incorrect - Answer is C. When a group's inodes run out, files overflow to the neighboring group in the same pair, keeping related files closer together.")

    # Question 4: True/False (should be True)
    if response.question_4_answer == True:
        score += 1.0
        feedback.append("Q4: Correct - Directories are spread but related files end up in consecutive groups")
    else:
        feedback.append(f"Q4: Incorrect - Answer is True. The -A 2 policy still spreads directories across the disk, but ensures overflow files go to adjacent groups.")

    # Question 5: Key benefit (should be B)
    if response.question_5_answer == "B":
        score += 1.0
        feedback.append("Q5: Correct - -A 2 balances spreading directories while maintaining locality")
    else:
        feedback.append(f"Q5: Incorrect - Answer is B. The key benefit is that -A 2 achieves a balance between spreading directories and keeping related files close together.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer=33,
        question_3_answer="C",
        question_4_answer=True,
        question_5_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

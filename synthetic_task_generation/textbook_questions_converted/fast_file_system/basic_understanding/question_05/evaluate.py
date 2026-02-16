#!/usr/bin/env python3
"""
Evaluation script for: FFS Dirspan Metric Analysis

Reference answers:
- Question 1: B (maximum distance between any two blocks in a directory)
- Question 2: /j (dirspan = 20)
- Question 3: B (reduces seek time when accessing multiple files)
- Question 4: True (FFS places files in same group as parent)
- Question 5: C (dirspan would increase significantly to 300+)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of FFS dirspan metric."""
    score = 0.0
    max_score = 5.0
    feedback = []

    # Question 1: What dirspan measures (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - Dirspan measures maximum distance between blocks in a directory")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. Dirspan is the maximum distance between any two inodes or data blocks within a directory.")

    # Question 2: Directory with smallest dirspan (should be /j)
    answer_normalized = response.question_2_answer.strip().lower()
    if answer_normalized in ["/j", "j", "directory /j", "directory j"]:
        score += 1.0
        feedback.append("Q2: Correct - Directory /j has the smallest dirspan (20)")
    else:
        feedback.append(f"Q2: Incorrect - Answer is /j. It has dirspan of 20, compared to / (28) and /t (34).")

    # Question 3: Why smaller dirspan is better (should be B)
    if response.question_3_answer == "B":
        score += 1.0
        feedback.append("Q3: Correct - Smaller dirspan reduces seek time for directory operations")
    else:
        feedback.append(f"Q3: Incorrect - Answer is B. When files are clustered together (small dirspan), the disk head doesn't need to move far when accessing multiple files.")

    # Question 4: FFS achieves good dirspan via same-group placement (should be True)
    if response.question_4_answer == True:
        score += 1.0
        feedback.append("Q4: Correct - FFS places files in same group as parent directory, achieving good dirspan")
    else:
        feedback.append(f"Q4: Incorrect - Answer is True. FFS's policy of placing file inodes in the same cylinder group as the parent directory directly optimizes for low dirspan.")

    # Question 5: What happens if scattered (should be C)
    if response.question_5_answer == "C":
        score += 1.0
        feedback.append("Q5: Correct - Scattering files across groups would dramatically increase dirspan")
    else:
        feedback.append(f"Q5: Incorrect - Answer is C. If files were scattered across 10 groups, dirspan could be 300+ (spanning nearly the entire disk) instead of 20-34.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer="/j",
        question_3_answer="B",
        question_4_answer=True,
        question_5_answer="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

#!/usr/bin/env python3
"""
Evaluation script for: FFS Manyfiles Allocation Policy

Reference answers:
- Question 1: B (files in root go to group 0, same as parent)
- Question 2: B (directories go to group with most free inodes)
- Question 3: True (files go to same group as parent directory)
- Question 4: B (improves locality for directory operations)
- Question 5: B (spread directories to balance load)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of FFS allocation policies."""
    score = 0.0
    max_score = 5.0
    feedback = []

    # Question 1: Files /a-/i placement (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - Files in root directory have their inodes in group 0 (same as parent)")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. FFS places file inodes in the same group as the parent directory.")

    # Question 2: Directory /j placement policy (should be B)
    if response.question_2_answer == "B":
        score += 1.0
        feedback.append("Q2: Correct - Directories are placed in the group with the most free inodes")
    else:
        feedback.append(f"Q2: Incorrect - Answer is B. FFS uses a different policy for directories: it looks for the group with the most free inodes.")

    # Question 3: Files in /j placement (should be True)
    if response.question_3_answer == True:
        score += 1.0
        feedback.append("Q3: Correct - Files in /j are placed in the same group as /j's inode")
    else:
        feedback.append(f"Q3: Incorrect - Answer is True. FFS places files in the same group as their parent directory.")

    # Question 4: Benefit of file placement near parent (should be B)
    if response.question_4_answer == "B":
        score += 1.0
        feedback.append("Q4: Correct - Placing files near parent improves locality for directory operations")
    else:
        feedback.append(f"Q4: Incorrect - Answer is B. Keeping files in the same group as their parent directory improves locality for operations like 'ls -l' that need to read multiple file inodes.")

    # Question 5: Why directories go to most free inodes (should be B)
    if response.question_5_answer == "B":
        score += 1.0
        feedback.append("Q5: Correct - Spreading directories balances load across cylinder groups")
    else:
        feedback.append(f"Q5: Incorrect - Answer is B. By placing directories in groups with the most free inodes, FFS spreads directories across the disk, preventing any single group from becoming a bottleneck.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer="B",
        question_3_answer=True,
        question_4_answer="B",
        question_5_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

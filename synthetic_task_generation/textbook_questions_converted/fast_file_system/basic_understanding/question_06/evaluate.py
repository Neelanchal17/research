#!/usr/bin/env python3
"""
Evaluation script for: FFS Inode Table Size Impact on Layout

Reference answers:
- Question 1: B (extra files overflow to other groups)
- Question 2: 4 files (root inode takes 1, leaving 4 for files /a-/d)
- Question 3: 3 (81/27.33 ≈ 2.96, rounds to 3)
- Question 4: False (reducing inode table size hurts locality)
- Question 5: B (directory contents scatter across groups)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of inode table size impact."""
    score = 0.0
    max_score = 5.0
    feedback = []

    # Question 1: What happens when group runs out of inodes (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - Extra files overflow to other cylinder groups")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. When a group's inode table is full, new files must be placed in other groups.")

    # Question 2: Files that can be in group 0 (should be 4)
    # Root directory (/) takes 1 inode, leaving 4 for files /a, /b, /c, /d
    if response.question_2_answer == 4:
        score += 1.0
        feedback.append("Q2: Correct - With 5 inodes per group, root (/) takes 1, leaving 4 for files /a-/d")
    else:
        feedback.append(f"Q2: Incorrect - Answer is 4. The root directory itself takes 1 inode, so only 4 files (/a, /b, /c, /d) can fit in group 0.")

    # Question 3: Factor increase in dirspan (should be 3)
    # 81 / 27.33 ≈ 2.96, rounds to 3
    if response.question_3_answer == 3:
        score += 1.0
        feedback.append("Q3: Correct - Dirspan increased by approximately 3x (81/27.33 ≈ 3)")
    else:
        feedback.append(f"Q3: Incorrect - Answer is 3. Average dirspan went from 27.33 to 81, which is approximately 3x (81/27.33 ≈ 2.96).")

    # Question 4: Reducing inode table size improves locality (should be False)
    if response.question_4_answer == False:
        score += 1.0
        feedback.append("Q4: Correct - Reducing inode table size hurts locality (increases dirspan)")
    else:
        feedback.append(f"Q4: Incorrect - Answer is False. Smaller inode tables cause files to scatter across groups, hurting locality.")

    # Question 5: Why dirspan increases (should be B)
    if response.question_5_answer == "B":
        score += 1.0
        feedback.append("Q5: Correct - Directory contents scatter when inodes run out")
    else:
        feedback.append(f"Q5: Incorrect - Answer is B. When a group's inodes are exhausted, files that would normally be placed together are forced into different groups.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer=4,
        question_3_answer=3,
        question_4_answer=False,
        question_5_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

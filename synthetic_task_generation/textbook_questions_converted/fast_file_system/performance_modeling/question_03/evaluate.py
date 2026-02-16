#!/usr/bin/env python3
"""
Evaluation script for: FFS Filespan Metric Analysis

Reference answers:
- Question 1: B (maximum distance between blocks)
- Question 2: B (file spread across 10 groups)
- Question 3: 372 (373 - 1)
- Question 4: 1 (40 blocks fits in one group with L=100)
- Question 5: B (higher L = lower filespan)
- Question 6: True (smaller filespan = better sequential reads)
- Question 7: 215 (5 * 40 + 15)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of filespan metric."""
    score = 0.0
    max_score = 7.0
    feedback = []

    # Question 1: What filespan measures (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - Filespan measures maximum distance between any two blocks")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. Filespan is the maximum distance between any two data blocks, or between the inode and any data block.")

    # Question 2: Why filespan is high with L=4 (should be B)
    if response.question_2_answer == "B":
        score += 1.0
        feedback.append("Q2: Correct - With L=4, file is spread across all 10 groups, causing high filespan")
    else:
        feedback.append(f"Q2: Incorrect - Answer is B. With L=4, the 40-block file is distributed with 4 blocks per group across all 10 groups, spanning nearly the entire disk.")

    # Question 3: Filespan calculation (should be 372)
    if response.question_3_answer == 372:
        score += 1.0
        feedback.append("Q3: Correct - Filespan = 373 - 1 = 372")
    else:
        feedback.append(f"Q3: Incorrect - Answer is 372. Filespan = last block address - first block address = 373 - 1 = 372.")

    # Question 4: Groups needed with L=100 (should be 1)
    if response.question_4_answer == 1:
        score += 1.0
        feedback.append("Q4: Correct - With L=100, all 40 blocks fit in 1 group")
    else:
        feedback.append(f"Q4: Incorrect - Answer is 1. With L=100, up to 100 blocks can be placed in one group, so 40 blocks easily fits in group 0 alone.")

    # Question 5: Relationship between L and filespan (should be B)
    if response.question_5_answer == "B":
        score += 1.0
        feedback.append("Q5: Correct - Higher L values result in lower filespan")
    else:
        feedback.append(f"Q5: Incorrect - Answer is B. Higher L allows more blocks per group, keeping files concentrated and reducing filespan.")

    # Question 6: Smaller filespan = better performance (should be True)
    if response.question_6_answer == True:
        score += 1.0
        feedback.append("Q6: Correct - Smaller filespan means less seeking, better sequential performance")
    else:
        feedback.append(f"Q6: Incorrect - Answer is True. A file with smaller filespan has its blocks closer together, requiring less seeking during sequential reads.")

    # Question 7: Address calculation (should be 215)
    # 5 * 40 + 15 = 200 + 15 = 215
    if response.question_7_answer == 215:
        score += 1.0
        feedback.append("Q7: Correct - Address = 5 * 40 + 15 = 215")
    else:
        feedback.append(f"Q7: Incorrect - Answer is 215. Using the formula: Group * 40 + Position = 5 * 40 + 15 = 200 + 15 = 215.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer="B",
        question_3_answer=372,
        question_4_answer=1,
        question_5_answer="B",
        question_6_answer=True,
        question_7_answer=215
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

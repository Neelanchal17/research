#!/usr/bin/env python3
"""
Evaluation script for: FFS Contiguous Allocation Policy

Reference answers:
- Question 1: B (skip regions with fewer than n contiguous free blocks)
- Question 2: False (single gaps are skipped, not filled first)
- Question 3: 4 (all 4 single-block gaps at 0, 2, 4, 6 are left unfilled)
- Question 4: B (improves sequential read performance)
- Question 5: A (files may need different groups if no large region exists)
- Question 6: True (contiguous blocks = better sequential reads)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of contiguous allocation policy."""
    score = 0.0
    max_score = 6.0
    feedback = []

    # Question 1: What -C 2 does (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - -C 2 skips regions with fewer than 2 contiguous free blocks")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. The -C n flag causes FFS to only allocate in regions with at least n contiguous free blocks.")

    # Question 2: Single gaps filled first (should be False)
    if response.question_2_answer == False:
        score += 1.0
        feedback.append("Q2: Correct - Single-block gaps are SKIPPED, not filled first")
    else:
        feedback.append(f"Q2: Incorrect - Answer is False. With -C 2, single-block gaps are skipped in favor of larger contiguous regions.")

    # Question 3: Number of gaps left unfilled (should be 4)
    if response.question_3_answer == 4:
        score += 1.0
        feedback.append("Q3: Correct - All 4 single-block gaps (at positions 0, 2, 4, 6) are left unfilled")
    else:
        feedback.append(f"Q3: Incorrect - Answer is 4. The gaps at positions 0, 2, 4, and 6 are all single blocks, so -C 2 skips all of them.")

    # Question 4: Benefit of contiguous allocation (should be B)
    if response.question_4_answer == "B":
        score += 1.0
        feedback.append("Q4: Correct - Contiguous allocation improves sequential read performance")
    else:
        feedback.append(f"Q4: Incorrect - Answer is B. When blocks are contiguous, sequential reads don't require seeks between blocks.")

    # Question 5: Tradeoff of high -C (should be A)
    if response.question_5_answer == "A":
        score += 1.0
        feedback.append("Q5: Correct - Files may need different groups if no large enough region exists")
    else:
        feedback.append(f"Q5: Incorrect - Answer is A. With a high -C value, if no sufficiently large contiguous region exists in the current group, allocation must go to another group.")

    # Question 6: Better sequential performance with -C 2 (should be True)
    if response.question_6_answer == True:
        score += 1.0
        feedback.append("Q6: Correct - Contiguous blocks enable better sequential read performance")
    else:
        feedback.append(f"Q6: Incorrect - Answer is True. Even though file /i starts at position 8 instead of 0, its blocks are contiguous, enabling sequential reads without seeks.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer=False,
        question_3_answer=4,
        question_4_answer="B",
        question_5_answer="A",
        question_6_answer=True
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

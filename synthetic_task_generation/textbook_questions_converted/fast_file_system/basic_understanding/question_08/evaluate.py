#!/usr/bin/env python3
"""
Evaluation script for: FFS File Fragmentation Analysis

Reference answers:
- Question 1: B (blocks fill gaps, becoming interleaved)
- Question 2: False (blocks are NOT contiguous, they're interleaved)
- Question 3: B (disk head must seek back and forth)
- Question 4: 8 (first 4 at 0,2,4,6 then remaining 4 at 8,9,10,11)
- Question 5: B (seeking within group still takes time)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response for understanding of file fragmentation."""
    score = 0.0
    max_score = 5.0
    feedback = []

    # Question 1: What happens to file /i's blocks (should be B)
    if response.question_1_answer == "B":
        score += 1.0
        feedback.append("Q1: Correct - Blocks fill gaps left by deleted files, becoming interleaved")
    else:
        feedback.append(f"Q1: Incorrect - Answer is B. FFS allocates from the first available positions, which means file /i's blocks fill the gaps (0, 2, 4, 6) first, then continue contiguously (8, 9, 10, 11).")

    # Question 2: Blocks stored contiguously (should be False)
    if response.question_2_answer == False:
        score += 1.0
        feedback.append("Q2: Correct - Blocks are NOT stored contiguously; they're interleaved")
    else:
        feedback.append(f"Q2: Incorrect - Answer is False. File /i's blocks are scattered at positions 0, 2, 4, 6, 8, 9, 10, 11, not contiguous.")

    # Question 3: Why checkerboard pattern is problematic (should be B)
    if response.question_3_answer == "B":
        score += 1.0
        feedback.append("Q3: Correct - Disk head must seek back and forth between non-contiguous blocks")
    else:
        feedback.append(f"Q3: Incorrect - Answer is B. With interleaved blocks, sequential reading requires the disk head to move back and forth, increasing seek time.")

    # Question 4: Position of 5th block (should be 8)
    if response.question_4_answer == 8:
        score += 1.0
        feedback.append("Q4: Correct - The 5th block is at position 8 (after positions 0, 2, 4, 6)")
    else:
        feedback.append(f"Q4: Incorrect - Answer is 8. Blocks 1-4 go to positions 0, 2, 4, 6 (the gaps). Block 5 goes to position 8 (first available after position 7).")

    # Question 5: Why fragmentation causes problems within group (should be B)
    if response.question_5_answer == "B":
        score += 1.0
        feedback.append("Q5: Correct - Seeking within a group still takes time for non-contiguous blocks")
    else:
        feedback.append(f"Q5: Incorrect - Answer is B. Even within a cylinder group, seeking between non-contiguous blocks takes time, degrading sequential read performance.")

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score, "max_score": max_score, "feedback": feedback}, final_score, None)


if __name__ == "__main__":
    # Test with correct answers
    test_response = Response_structure(
        question_1_answer="B",
        question_2_answer=False,
        question_3_answer="B",
        question_4_answer=8,
        question_5_answer="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

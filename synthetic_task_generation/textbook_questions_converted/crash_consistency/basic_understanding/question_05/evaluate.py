import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the file inode pointing to dead block question.

    Analysis:
    Scenario A:
    - Inode 3: [d a:-1 r:1] - directory with no data block, orphan (not in root entries properly)
    - Inode 4: [f a:6 r:1] - file pointing to block 6
    - Data bitmap: 11100000 - only blocks 0,1,2 allocated
    - Block 6 is NOT allocated -> dead block pointer

    Scenario B:
    - Inode 3: [f a:5 r:1] - file pointing to block 5
    - Data bitmap: 11100000 - only blocks 0,1,2 allocated
    - Block 5 is NOT allocated -> dead block pointer
    - Data shows content_c exists at position 5

    Correct answers:
    - Part A: C (address -1 means no data block allocated)
    - Part B: B (dead block pointer - block 6 not marked as allocated)
    - Part C: C (block 5 not allocated in bitmap but inode references it)
    - Part D: B (mark block as allocated to preserve data)
    """
    score = 0.0
    total_parts = 4

    # Part A: What does a:-1 indicate
    if response.part_a_answer.strip().upper() == "C":
        score += 1.0

    # Part B: Is inode 4 pointing to block 6 a problem
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Inconsistency in Scenario B
    if response.part_c_answer.strip().upper() == "C":
        score += 1.0

    # Part D: Repair action for valid data in dead block
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

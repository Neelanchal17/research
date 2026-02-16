import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the directory orphan and dead block detection question.

    Analysis:
    Scenario 1: Inode 3 is [d a:-1 r:1] - allocated directory with no data,
                but root only has entries for inodes 1,2 -> orphan directory with no data
    Scenario 2: Inode 3 is [f a:7 r:1] - file pointing to block 7
                Data bitmap is 11100000 - only blocks 0,1,2 allocated
                Block 7 is NOT allocated -> dead block pointer
    Scenario 3: Inode 3 is [d a:5 r:2] - directory referenced by (orphan,3) in root
                Block 5 exists with data but bitmap shows 11100000 (blocks 0,1,2)
                Block 5 is NOT allocated -> dead block pointer

    Correct answers:
    - Part A: B (orphan directory with no data)
    - Part B: B (dead block pointer - block 7 not in bitmap)
    - Part C: B (free the inode since no data to preserve)
    - Part D: B (mark block as allocated to match actual usage)
    """
    score = 0.0
    total_parts = 4

    # Part A: Type of corruption in Scenario 1
    if response.part_a_answer.strip().upper() == "B":
        score += 1.0

    # Part B: What's wrong in Scenario 2
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Repair for orphan directory
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: Repair for dead block with valid data
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

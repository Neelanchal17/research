import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the orphan inode corruption question.

    File system analysis:
    - Inode 0 (root): referenced by itself (.)
    - Inode 1 (x): referenced by root directory entry (x,1)
    - Inode 2 (y): referenced by root directory entry (y,2)
    - Inode 3 (sub): referenced by root directory entry (sub,3)
    - Inode 4 (z): referenced by sub directory entry (z,4)
    - Inode 11: allocated in bitmap but NO directory entry points to it = ORPHAN

    Correct answers:
    - Part A: 11 (inode 11 is allocated but unreferenced)
    - Part B: B (file type 'f')
    - Part C: B (address is -1, no data block)
    - Part D: B (simply free the inode since no data to preserve)
    """
    score = 0.0
    total_parts = 4

    # Part A: Orphan inode number
    if response.part_a_inode_number == 11:
        score += 1.0

    # Part B: Type of orphan
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Has data block?
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: Repair action
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

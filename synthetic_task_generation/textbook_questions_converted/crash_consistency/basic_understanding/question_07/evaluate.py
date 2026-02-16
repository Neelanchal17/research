import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the orphan file with no data question.

    Analysis:
    - Inode bitmap: 1110100000000000 (inodes 0,1,2,4 allocated)
    - Directory entries: (.,0) (..,0) (file1,1) (file2,2) - references inodes 0,1,2
    - Inode 4: [f a:-1 r:1] - allocated but NOT referenced = ORPHAN
    - Inode 4 has a:-1 meaning no data block

    Correct answers:
    - Part A: 4 (inode 4 is allocated but no directory entry points to it)
    - Part B: B (no data, address is -1)
    - Part C: C (zero bytes lost - empty file)
    - Part D: B (just free the inode, no data block to worry about)
    """
    score = 0.0
    total_parts = 4

    # Part A: Orphan inode number
    if response.part_a_inode_number == 4:
        score += 1.0

    # Part B: Has data?
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Data loss
    if response.part_c_answer.strip().upper() == "C":
        score += 1.0

    # Part D: Repair procedure
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the orphan directory with no data question.

    Analysis:
    - Inode bitmap: 1110100000000000 (inodes 0,1,2,4 allocated)
    - Directory entries: root has (.,0) (..,0) (file1,1) (file2,2)
    - Referenced inodes: 0,1,2
    - Inode 4: [d a:-1 r:1] - directory, allocated, but NO reference = ORPHAN
    - Inode 4 has a:-1 meaning no data block (empty directory)

    Correct answers:
    - Part A: 4 (inode 4 is orphan directory)
    - Part B: B (compare inode bitmap with directory traversal)
    - Part C: B (trust directory entries as source of truth)
    - Part D: C (no data lost since a:-1)
    """
    score = 0.0
    total_parts = 4

    # Part A: Orphan directory inode number
    if response.part_a_inode_number == 4:
        score += 1.0

    # Part B: Redundant information for detection
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: Source of truth
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: Data loss
    if response.part_d_answer.strip().upper() == "C":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

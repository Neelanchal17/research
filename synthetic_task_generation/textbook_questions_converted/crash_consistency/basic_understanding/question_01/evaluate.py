import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the file system structure question.

    Correct answers:
    - Part A: 5 regular files (inodes 2, 3, 5, 6, 7 are type 'f')
    - Part B: A (/p/n/j - inode 0 -> p(1) -> n(4) -> j(6))
    - Part C: 2 (root directory has entry (m,2))
    - Part D: 0 (directory /p/n contains only files j and l, no subdirectories)
    """
    score = 0.0
    total_parts = 4

    # Part A: Count of regular files
    # Looking at inodes: [d] [d] [f] [f] [d] [f] [f] [f]
    # Files are at indices 2, 3, 5, 6, 7 = 5 files
    if response.part_a_file_count == 5:
        score += 1.0

    # Part B: Path to inode 6
    # Root (0) has entry p->1, dir 1 has entry n->4, dir 4 has entry j->6
    # So path is /p/n/j = option A
    if response.part_b_answer.strip().upper() == "A":
        score += 1.0

    # Part C: Inode for /m
    # Root directory data block has entry (m, 2)
    if response.part_c_inode_number == 2:
        score += 1.0

    # Part D: Subdirectories in /p/n
    # Directory /p/n (inode 4) has data: [(.,4) (..,1) (j,6) (l,3)]
    # j->6 is type 'f', l->3 is type 'f'
    # So 0 subdirectories
    if response.part_d_subdirectory_count == 0:
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

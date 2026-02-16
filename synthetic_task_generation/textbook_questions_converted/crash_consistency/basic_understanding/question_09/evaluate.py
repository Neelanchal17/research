import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for the inode type corruption question.

    Analysis:
    Scenario A: File data being parsed as directory = garbage entries
    Scenario B:
    - Inode 6 shows [f a:4 r:2] but was originally a directory
    - Data block 4 contains [(.,6) (..,0) (readme,7)]
    - Wait, looking at the problem again, block 4 has [(.,4) (..,3)]
    - Block 6 has [(.,6) (..,0) (readme,7)]
    - Inode 6 points to block 4, which has [(.,4) (..,3)]
    - Actually the data shows block 6 (index 6) has the directory entries for inode 6
    - But inode 6 has a:4, so it points to block 4
    - Block 4 = [(.,4) (..,3)] - this is directory entries with . pointing to 4
    - This doesn't match inode 6... let me re-read

    Actually wait - the data block CONTENTS at index 4 show [(.,4) (..,3)]
    The '.' entry points to inode 4, but this block is for inode 6?
    Let me look at block 6: [(.,6) (..,0) (readme,7)]
    This has . pointing to 6, which would be correct for inode 6's directory.

    But inode 6 has a:4, pointing to block 4.
    Block 4 contents: [(.,4) (..,3)] - this looks like it's actually for inode 4's directory

    This seems like there might be block pointer corruption too, or the scenario
    description is slightly off. For the purposes of this question:
    - Data block contents having '.' and '..' entries proves it's a directory
    - The correct fix is to change type back to 'd'

    Correct answers:
    - Part A: B (file data parsed as garbage directory entries)
    - Part B: B (block contains . and .. directory entries)
    - Part C: B (check if data matches declared type format)
    - Part D: B (change type from 'f' to 'd')
    """
    score = 0.0
    total_parts = 4

    # Part A: What happens when file is read as directory
    if response.part_a_answer.strip().upper() == "B":
        score += 1.0

    # Part B: Evidence that block proves directory type
    if response.part_b_answer.strip().upper() == "B":
        score += 1.0

    # Part C: How to detect type corruption
    if response.part_c_answer.strip().upper() == "B":
        score += 1.0

    # Part D: Correct repair action
    if response.part_d_answer.strip().upper() == "B":
        score += 1.0

    final_score = score / total_parts
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)

#!/usr/bin/env python3
"""
Reference answer for: Wrong Block Group Selection for New Directory (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#define DIRECTORY_PENALTY 10

int select_cylinder_group_for_directory(struct ffs *fs, int parent_cg) {
    int best_cg = -1;
    int best_score = -1;

    for (int cg = 0; cg < fs->num_cylinder_groups; cg++) {
        int free_inodes = fs->cg_free_inodes[cg];
        int free_blocks = fs->cg_free_blocks[cg];
        int num_dirs = fs->cg_num_directories[cg];

        // Skip CGs with no free space
        if (free_inodes == 0 || free_blocks == 0) {
            continue;
        }

        // FIX: Penalize groups with more directories to spread them across groups
        int score = free_inodes + free_blocks - (num_dirs * DIRECTORY_PENALTY);

        if (score > best_score) {
            best_score = score;
            best_cg = cg;
        }
    }
    return best_cg;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")

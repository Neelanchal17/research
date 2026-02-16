#!/usr/bin/env python3
"""
Reference answer for: Invalid Page Count Reset Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void invalidate_page(struct block_manager *mgr, int block, int page) {
    mgr->invalid_counts[block]++;
}

void erase_block(struct block_manager *mgr, int block) {
    nand_erase(block);
    mgr->invalid_counts[block] = 0;  // FIX: Reset invalid count after erase
}

int get_invalid_count(struct block_manager *mgr, int block) {
    return mgr->invalid_counts[block];
}

int select_gc_victim(struct block_manager *mgr) {
    int max_invalid = 0, victim = 0;
    for (int i = 0; i < mgr->num_blocks; i++) {
        if (mgr->invalid_counts[i] > max_invalid) {
            max_invalid = mgr->invalid_counts[i];
            victim = i;
        }
    }
    return victim;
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

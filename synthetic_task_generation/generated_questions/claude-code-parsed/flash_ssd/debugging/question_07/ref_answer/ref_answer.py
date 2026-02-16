#!/usr/bin/env python3
"""
Reference answer for: Erase Count Tracking Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void erase_block(struct block_manager *mgr, int block) {
    perform_erase(block);
    mgr->erase_counts[block]++;  // FIX: Use 'block' parameter, not 'current_block'
}

int get_most_worn_block(struct block_manager *mgr) {
    int max_idx = 0;
    for (int i = 1; i < mgr->num_blocks; i++) {
        if (mgr->erase_counts[i] > mgr->erase_counts[max_idx]) {
            max_idx = i;
        }
    }
    return max_idx;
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

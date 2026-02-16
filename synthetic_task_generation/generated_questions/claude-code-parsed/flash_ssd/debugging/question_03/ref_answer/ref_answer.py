#!/usr/bin/env python3
"""
Reference answer for: Page State Transition Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
bool program_page(struct block *block, int page_num, void *data) {
    PageState state = block->page_states[page_num];

    // FIX: Only allow programming ERASED pages, not INVALID pages
    if (state != ERASED) {
        return false;
    }

    nand_program(block->id, page_num, data);
    block->page_states[page_num] = VALID;
    return true;
}

bool invalidate_page(struct block *block, int page_num) {
    if (block->page_states[page_num] != VALID) {
        return false;
    }
    block->page_states[page_num] = INVALID;
    return true;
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

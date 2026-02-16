#!/usr/bin/env python3
"""
Reference answer for: TRIM Race Condition Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void handle_trim(struct ftl *ftl, uint64_t lba) {
    int64_t ppa = ftl->l2p_map[lba];

    if (ppa != INVALID_PPA) {
        // FIX: Use atomic compare-and-swap to prevent race with concurrent writes
        if (atomic_cas(&ftl->l2p_map[lba], ppa, INVALID_PPA)) {
            mark_page_invalid(ftl, ppa);
            ftl->trim_success++;
        } else {
            // Mapping changed - another thread wrote new data, skip TRIM
            ftl->trim_skip++;
        }
    }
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

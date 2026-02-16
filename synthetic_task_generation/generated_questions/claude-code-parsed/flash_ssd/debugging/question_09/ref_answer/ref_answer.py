#!/usr/bin/env python3
"""
Reference answer for: Channel Lock Deadlock Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void perform_gc(struct ftl *ftl) {
    int victim = select_victim_block(ftl);
    int victim_channel = get_block_channel(victim);

    // FIX: Use try_lock to avoid deadlock when channel is already locked
    if (!try_lock_channel(ftl, victim_channel)) {
        // Channel is already locked, skip GC this time
        return;
    }

    /* GC operations */
    unlock_channel(ftl, victim_channel);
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

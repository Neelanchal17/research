#!/usr/bin/env python3
"""
Reference answer for: f2fs Roll Forward Recovery Off-by-One
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
bool validate_segment(const uint8_t *segment, uint32_t expected_seq);

int recover_from_checkpoint(struct checkpoint *cp, uint8_t *disk, size_t seg_size) {
    int recovered = 0;
    uint32_t pos = cp->log_position;
    uint32_t seq = cp->next_seq;

    /* FIX: Start checking from current position, don't increment before first check */
    /* (was incrementing pos++ and seq++ before the while loop, skipping first segment) */
    while (validate_segment(disk + pos * seg_size, seq)) {
        recovered++;
        pos++;
        seq++;
    }

    return recovered;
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

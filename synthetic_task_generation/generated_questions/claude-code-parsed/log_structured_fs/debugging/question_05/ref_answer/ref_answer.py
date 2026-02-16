#!/usr/bin/env python3
"""
Reference answer for: f2fs struct segment Buffer Overflow
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void segbuf_init(struct segment_buffer *sb) {
    sb->offset = 0;
}

int segbuf_write(struct segment_buffer *sb, const uint8_t *data, size_t len) {
    /* FIX: Check BEFORE writing (was checking after) */
    if (sb->offset + len > SEGMENT_SIZE) {
        return -1;
    }

    int start = sb->offset;
    memcpy(sb->buffer + sb->offset, data, len);
    sb->offset += len;

    return start;  /* Return start position */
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

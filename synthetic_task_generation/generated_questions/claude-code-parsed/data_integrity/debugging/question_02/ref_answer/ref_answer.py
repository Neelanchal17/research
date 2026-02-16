#!/usr/bin/env python3
"""
Reference answer for: Silent Corruption Not Detected
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
bool verify_block(struct block *block, int expected_block_num) {
    /* Verify checksum over data content */
    u32 computed = crc32_simple(block->data, sizeof(block->data));
    if (computed != block->checksum) {
        return false;
    }

    /* Also verify block location to detect misdirected writes */
    if (block->block_num != (u32)expected_block_num) {
        return false;
    }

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

#!/usr/bin/env python3
"""
Reference answer for: DMA Buffer Alignment Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int setup_dma_transfer(struct dma_controller *dma, void *buffer, size_t size) {
    /* Check alignment first */
    if ((uintptr_t)buffer % DMA_ALIGNMENT != 0) {
        return -EINVAL;
    }

    /* Validate size before using */
    if (size == 0 || size > DMA_MAX_TRANSFER) {
        return -1;
    }

    dma->src_addr = (uintptr_t)buffer;
    dma->length = size;
    dma->control = DMA_START;
    return 0;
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

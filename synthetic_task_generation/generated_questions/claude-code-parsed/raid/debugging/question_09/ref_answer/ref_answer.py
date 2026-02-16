#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID Stripe Range Calculation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Calculate which stripes an I/O touches */
int calculate_stripe_range(uint64_t offset, uint32_t length,
                           struct raid_io *io) {
    io->offset = offset;
    io->length = length;
    /* Fixed: Use STRIPE_SIZE for individual stripe boundaries, not STRIPE_WIDTH */
    io->first_stripe = offset / STRIPE_SIZE;
    uint64_t end_offset = offset + length;
    /* Fixed: Handle boundary correctly - subtract 1 from end offset for last stripe */
    io->last_stripe = (end_offset > 0) ? (end_offset - 1) / STRIPE_SIZE : 0;
    io->num_stripes = io->last_stripe - io->first_stripe + 1;

    return io->num_stripes;
}

/* Check if I/O is stripe-aligned */
int is_stripe_aligned(uint64_t offset, uint32_t length) {
    return (offset % STRIPE_SIZE == 0) && (length % STRIPE_SIZE == 0);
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

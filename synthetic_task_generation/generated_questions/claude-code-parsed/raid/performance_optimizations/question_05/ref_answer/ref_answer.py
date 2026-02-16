#!/usr/bin/env python3
"""
Reference answer for: RAID Stripe Alignment
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void aio_init(struct aligned_io *aio) {
    aio->total_ios = 0;
    aio->aligned_ios = 0;
    aio->splits_performed = 0;
    aio->bytes_padded = 0;
}

static bool is_aligned(int offset, int length) {
    /* Check if I/O is within a single stripe */
    int start_stripe = offset / STRIPE_SIZE;
    int end_stripe = (offset + length - 1) / STRIPE_SIZE;
    return start_stripe == end_stripe;
}

int aio_write_optimized(struct aligned_io *aio, int offset, int length) {
    if (length <= 0) return -1;

    /* If already aligned, just count it */
    if (is_aligned(offset, length)) {
        aio->total_ios++;
        aio->aligned_ios++;
        return 1;
    }

    /* Split unaligned I/O at stripe boundaries */
    int start_stripe = offset / STRIPE_SIZE;
    int end_stripe = (offset + length - 1) / STRIPE_SIZE;

    for (int s = start_stripe; s <= end_stripe; s++) {
        int stripe_start = s * STRIPE_SIZE;
        int stripe_end = stripe_start + STRIPE_SIZE;

        int io_start = (offset > stripe_start) ? offset : stripe_start;
        int io_end = (offset + length < stripe_end) ? offset + length : stripe_end;

        if (io_end > io_start) {
            aio->total_ios++;
            aio->aligned_ios++;  /* Each sub-I/O is now aligned */
        }
    }

    aio->splits_performed++;
    return end_stripe - start_stripe + 1;
}

int aio_read_optimized(struct aligned_io *aio, int offset, int length) {
    /* Same logic as write */
    return aio_write_optimized(aio, offset, length);
}

double get_alignment_ratio(struct aligned_io *aio) {
    if (aio->total_ios == 0) return 100.0;
    return (double)aio->aligned_ios / aio->total_ios * 100.0;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

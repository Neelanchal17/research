#!/usr/bin/env python3
"""
Reference answer for: RAID Scrubbing and Verification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void scrub_init(RAIDScrubber *scrubber) {
    memset(scrubber, 0, sizeof(RAIDScrubber));
    scrubber->current_stripe = 0;
    scrubber->scrub_in_progress = false;
}

int scrub_start(RAIDScrubber *scrubber) {
    scrubber->current_stripe = 0;
    scrubber->errors_found = 0;
    scrubber->errors_corrected = 0;
    scrubber->log_count = 0;
    scrubber->scrub_in_progress = true;
    return 0;
}

int scrub_stripe(RAIDScrubber *scrubber) {
    if (!scrubber->scrub_in_progress ||
        scrubber->current_stripe >= NUM_STRIPES) {
        return -1;
    }

    int s = scrubber->current_stripe;

    /* Verify parity */
    uint8_t computed[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            computed[i] ^= scrubber->disks[d][s][i];
        }
    }

    /* Check if XOR is zero (valid parity) */
    bool error = false;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        if (computed[i] != 0) {
            error = true;
            break;
        }
    }

    if (error) {
        scrubber->errors_found++;

        /* Log error */
        if (scrubber->log_count < 100) {
            scrubber->error_log[scrubber->log_count].stripe = s;
            scrubber->error_log[scrubber->log_count].disk = -1;
            scrubber->error_log[scrubber->log_count].corrected = true;
            scrubber->log_count++;
        }

        /* Attempt correction by recomputing parity */
        memset(scrubber->disks[NUM_DISKS-1][s], 0, BLOCK_SIZE);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                scrubber->disks[NUM_DISKS-1][s][i] ^= scrubber->disks[d][s][i];
            }
        }
        scrubber->errors_corrected++;
    }

    scrubber->current_stripe++;
    if (scrubber->current_stripe >= NUM_STRIPES) {
        scrubber->scrub_in_progress = false;
    }

    return error ? 1 : 0;
}

int scrub_progress(RAIDScrubber *scrubber) {
    return (scrubber->current_stripe * 100) / NUM_STRIPES;
}

bool scrub_is_complete(RAIDScrubber *scrubber) {
    return scrubber->current_stripe >= NUM_STRIPES;
}

int scrub_errors_found(RAIDScrubber *scrubber) {
    return scrubber->errors_found;
}

int scrub_errors_corrected(RAIDScrubber *scrubber) {
    return scrubber->errors_corrected;
}

void scrub_inject_error(RAIDScrubber *scrubber, int stripe, int disk) {
    /* Flip some bits to create parity inconsistency */
    scrubber->disks[disk][stripe][0] ^= 0xFF;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

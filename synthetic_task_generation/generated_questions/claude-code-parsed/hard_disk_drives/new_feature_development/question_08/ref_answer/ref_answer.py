#!/usr/bin/env python3
"""
Reference answer for: Disk Write Verification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static unsigned int simple_rand(unsigned int *seed) {
    *seed = *seed * 1103515245 + 12345;
    return (*seed / 65536) % 32768;
}

void verifier_init(DiskWriteVerifier *v, int mode) {
    memset(v, 0, sizeof(DiskWriteVerifier));
    v->mode = mode;
    v->verify_percentage = 100;
    v->random_seed = 12345;
    v->stats.writes_total = 0;
    v->stats.writes_verified = 0;
    v->stats.verification_failures = 0;
    v->stats.verification_passes = 0;
}

WriteResult verifier_write_with_verify(DiskWriteVerifier *v, int sector, const uint8_t *data, int size) {
    WriteResult result = {false, false, false};

    if (sector < 0 || sector >= MAX_SECTORS || size > SECTOR_SIZE) {
        return result;
    }

    /* Perform the write */
    memcpy(v->storage[sector], data, size);
    v->sector_written[sector] = true;
    result.success = true;
    v->stats.writes_total++;

    /* Determine if we should verify */
    bool should_verify = false;
    if (v->mode == MODE_ALL) {
        should_verify = true;
    } else if (v->mode == MODE_SAMPLE) {
        int rand_val = simple_rand(&v->random_seed) % 100;
        should_verify = (rand_val < v->verify_percentage);
    }

    if (should_verify) {
        /* Read back and verify */
        if (memcmp(v->storage[sector], data, size) == 0) {
            result.verified = true;
            result.verification_passed = true;
            v->stats.verification_passes++;
        } else {
            result.verified = true;
            result.verification_passed = false;
            v->stats.verification_failures++;
        }
        v->stats.writes_verified++;
    }

    return result;
}

void verifier_set_verify_percentage(DiskWriteVerifier *v, int percentage) {
    if (percentage < 0) percentage = 0;
    if (percentage > 100) percentage = 100;
    v->verify_percentage = percentage;
}

bool verifier_force_verify(DiskWriteVerifier *v, int sector) {
    if (sector < 0 || sector >= MAX_SECTORS) {
        return false;
    }
    if (!v->sector_written[sector]) {
        return false;
    }
    /* In a real system, we'd read from disk and compare with a stored checksum */
    /* For simulation, written data is always valid */
    return true;
}

VerifyStats verifier_get_stats(DiskWriteVerifier *v) {
    return v->stats;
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

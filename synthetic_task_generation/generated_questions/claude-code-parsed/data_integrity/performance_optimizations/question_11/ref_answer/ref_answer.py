#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 11: Probabilistic Verification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
/* Linear Congruential Generator for deterministic random numbers */
static uint32_t lcg_rand(uint32_t *state) {
    *state = *state * 1103515245 + 12345;
    return (*state >> 16) & 0x7fff;
}

void prob_verifier_init(ProbVerifier *pv, int sample_rate_percent, uint32_t seed) {
    if (sample_rate_percent < 0) sample_rate_percent = 0;
    if (sample_rate_percent > 100) sample_rate_percent = 100;
    pv->sample_rate_percent = sample_rate_percent;
    pv->rand_state = seed;
    pv->burst_remaining = 0;
}

bool prob_should_verify(ProbVerifier *pv, uint64_t sector_id) {
    /* In burst mode, always verify */
    if (pv->burst_remaining > 0) {
        return true;
    }

    /* 100% always verifies, 0% never verifies */
    if (pv->sample_rate_percent >= 100) {
        return true;
    }
    if (pv->sample_rate_percent <= 0) {
        return false;
    }

    /* Random sampling */
    uint32_t rand_val = lcg_rand(&pv->rand_state) % 100;
    return rand_val < (uint32_t)pv->sample_rate_percent;
}

void prob_record_failure(ProbVerifier *pv) {
    pv->burst_remaining = BURST_COUNT;
}

void prob_record_success(ProbVerifier *pv) {
    if (pv->burst_remaining > 0) {
        pv->burst_remaining--;
    }
}

int prob_get_sample_rate(ProbVerifier *pv) {
    return pv->sample_rate_percent;
}

void prob_set_sample_rate(ProbVerifier *pv, int new_rate) {
    if (new_rate < 0) new_rate = 0;
    if (new_rate > 100) new_rate = 100;
    pv->sample_rate_percent = new_rate;
}

bool prob_is_burst_mode(ProbVerifier *pv) {
    return pv->burst_remaining > 0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

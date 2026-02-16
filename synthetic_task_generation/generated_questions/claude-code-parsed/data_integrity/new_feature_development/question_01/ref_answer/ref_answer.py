#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 1: End-to-End Data Integrity

Answer Derivation:
    This question tests understanding of end-to-end data integrity
    using T10 DIF (Data Integrity Field). Key aspects:
    1. Complete protection chain from app to disk
    2. T10 DIF format and usage
    3. Performance and compatibility considerations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
int e2e_integrity_init(struct e2e_integrity_ctx *ctx, unsigned int pi_type) {
    if (ctx == NULL) return -EINVAL;

    ctx->pi_type = pi_type;
    ctx->dif_enabled = false;
    ctx->app_tag = 0;

    return 0;
}

void e2e_generate_pi(struct t10_pi_tuple *pi, const void *data, sector_t sector, u16 app_tag) {
    /* Guard tag: CRC16 of data */
    pi->guard_tag = cpu_to_be16(crc_t10dif(0, data, SECTOR_SIZE));

    /* Application tag: caller-provided */
    pi->app_tag = cpu_to_be16(app_tag);

    /* Reference tag: lower 32 bits of sector number */
    pi->ref_tag = cpu_to_be32((u32)(sector & 0xFFFFFFFF));
}

int e2e_verify_pi(const struct t10_pi_tuple *pi, const void *data, sector_t sector) {
    u16 computed_crc;
    u32 expected_ref;

    /* Verify guard tag */
    computed_crc = crc_t10dif(0, data, SECTOR_SIZE);
    if (pi->guard_tag != cpu_to_be16(computed_crc))
        return -EIO;  /* Data corruption */

    /* Verify reference tag */
    expected_ref = (u32)(sector & 0xFFFFFFFF);
    if (pi->ref_tag != cpu_to_be32(expected_ref))
        return -EIO;  /* Misdirected write */

    return 0;
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

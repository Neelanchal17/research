#!/usr/bin/env python3
"""
Reference answer for: Read-After-Write Verification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
void verifier_init(struct raw_verifier *v, struct storage *s) {
    v->storage = s;
    v->writes = 0;
    v->verified = 0;
    v->lost = 0;
}

int verifier_verified_write(struct raw_verifier *v, uint32_t block_id, const uint8_t *data, size_t len) {
    v->writes++;

    if (!v->storage->write(block_id, data, len)) {
        return STATUS_FAILED;
    }

    uint8_t buffer[64];
    size_t read_len;
    if (!v->storage->read(block_id, buffer, &read_len)) {
        return STATUS_FAILED;
    }

    if (read_len != len || memcmp(buffer, data, len) != 0) {
        v->lost++;
        return STATUS_LOST_WRITE;
    }

    v->verified++;
    return STATUS_OK;
}

void verifier_get_stats(struct raw_verifier *v, uint32_t *writes, uint32_t *verified, uint32_t *lost) {
    *writes = v->writes;
    *verified = v->verified;
    *lost = v->lost;
}
"""

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())

#!/usr/bin/env python3
"""
Reference answer for: Dedup Hash Collision Detection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Forward declaration for hash function provided in test harness */
u64 simple_hash(const u8 *data, size_t len);

/* Compute chunk hash using the hash function */
u64 compute_chunk_hash(const u8 *data, size_t len) {
    return simple_hash(data, len);
}

/* Verify dedup entry matches the data - detect hash collisions */
bool verify_dedup_entry(const struct dedup_entry *entry, const u8 *data, size_t len) {
    /* First check if hashes match */
    u64 computed_hash = compute_chunk_hash(data, len);
    if (computed_hash != entry->hash) {
        return false;
    }

    /* Hash matches - verify actual data to detect collisions */
    if (memcmp(entry->data, data, len) != 0) {
        /* Hash collision - hashes match but data differs */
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

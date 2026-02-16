#!/usr/bin/env python3
"""
Reference answer for: Timing-Based Checksum Attack
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

/* Kernel compatibility types */
typedef uint8_t u8;

/* Constant-time memory comparison to prevent timing attacks */
bool verify_hmac(const u8 *computed, const u8 *stored, size_t len) {
    volatile u8 result = 0;
    size_t i;

    /* XOR all bytes together - takes constant time regardless of match position */
    for (i = 0; i < len; i++) {
        result |= computed[i] ^ stored[i];
    }

    /* Return true only if all bytes matched (result is 0) */
    return result == 0;
}

/* Compute checksum for journal data */
u32 compute_journal_checksum(const u8 *data, size_t len) {
    u32 sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

/* Create a journal entry with data and checksum */
void create_journal_entry(struct journal_entry *entry, u64 sequence, const u8 *data, u32 len) {
    entry->sequence = sequence;
    entry->data_len = len;

    /* Copy data to entry */
    if (len > 256) len = 256;  /* Prevent overflow */
    memcpy(entry->data, data, len);

    /* Compute and store checksum */
    entry->checksum = compute_journal_checksum(entry->data, len);
}

/* Verify journal entry using constant-time comparison */
bool verify_journal_entry(struct journal_entry *entry) {
    u32 computed = compute_journal_checksum(entry->data, entry->data_len);

    /* Use constant-time comparison to prevent timing attacks */
    volatile u32 diff = computed ^ entry->checksum;
    return diff == 0;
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

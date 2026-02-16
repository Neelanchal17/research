#!/usr/bin/env python3
"""
Reference answer for: Copy-On-Write Data Integrity
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Forward declaration for checksum function provided in test harness */
u32 page_checksum(const u8 *data, size_t len);

/* Initialize copy-on-write structure */
void cow_init(struct copy_on_write *cow, u8 *data, size_t len) {
    cow->original = data;
    cow->snapshot = NULL;
    cow->modified = false;
    cow->checksum = page_checksum(data, len);
}

/* Create snapshot of current data */
void cow_snapshot(struct copy_on_write *cow) {
    if (cow->snapshot != NULL && cow->original != NULL) {
        memcpy(cow->snapshot, cow->original, 64);
    }
}

/* Write data to COW buffer (triggers copy) */
void cow_write(struct copy_on_write *cow, size_t offset, const u8 *data, size_t len) {
    /* Perform the write */
    memcpy(cow->original + offset, data, len);

    /* Mark as modified */
    cow->modified = true;

    /* Update checksum */
    cow->checksum = page_checksum(cow->original, 64);
}

/* Verify data integrity by checking checksum */
bool cow_verify(struct copy_on_write *cow) {
    u32 computed = page_checksum(cow->original, 64);
    return computed == cow->checksum;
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

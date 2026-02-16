#!/usr/bin/env python3
"""
Reference answer for: T10-DIF Data Integrity
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Forward declaration for CRC function provided in test harness */
u16 crc16_t10dif(const void *data, size_t len);

/* Generate T10-DIF for a sector */
void generate_dif(const u8 *data, size_t len, u32 ref_tag, struct t10_dif *dif) {
    dif->guard_tag = crc16_t10dif(data, len);
    dif->app_tag = 0;
    dif->ref_tag = ref_tag;
}

/* Verify T10-DIF for a sector */
bool verify_dif(const u8 *data, size_t len, const struct t10_dif *dif, u32 expected_ref) {
    /* Check reference tag */
    if (dif->ref_tag != expected_ref) {
        return false;
    }

    /* Compute and check guard tag (CRC) */
    u16 computed_crc = crc16_t10dif(data, len);
    if (computed_crc != dif->guard_tag) {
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

#!/usr/bin/env python3
"""
Reference answer for: CHS to LBA Conversion Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
uint32_t chs_to_lba(struct disk_geometry *g, int cyl, int head, int sector) {
    uint32_t lba = (cyl * g->heads_per_cylinder + head) * g->sectors_per_track + (sector - 1);
    return lba;
}

void lba_to_chs(struct disk_geometry *g, uint32_t lba, int *cyl, int *head, int *sector) {
    int spc = g->heads_per_cylinder * g->sectors_per_track;
    *cyl = lba / spc;
    int rem = lba % spc;
    *head = rem / g->sectors_per_track;
    *sector = (rem % g->sectors_per_track) + 1;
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

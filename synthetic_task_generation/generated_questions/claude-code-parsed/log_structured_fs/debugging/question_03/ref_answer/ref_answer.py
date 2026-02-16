#!/usr/bin/env python3
"""
Reference answer for: f2fs struct checkpoint Region Not Persisted
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
bool lfs_update_checkpoint(struct lfs *fs, int32_t imap_addr, uint32_t log_end) {
    /* Update in-memory checkpoint */
    fs->cr.timestamp++;
    fs->cr.imap_addr = imap_addr;
    fs->cr.log_end = log_end;
    fs->cr.valid = true;

    /* Alternate between CR locations for atomic update */
    fs->active_cr = 1 - fs->active_cr;
    int cr_addr = (fs->active_cr == 0) ? CR_ADDR_1 : CR_ADDR_2;

    /* FIX: Write checkpoint to disk */
    write_to_disk(fs->disk, cr_addr, &fs->cr, sizeof(fs->cr));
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

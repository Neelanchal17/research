#!/usr/bin/env python3
"""
Reference answer for: FTL Mapping Persistence Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int64_t get_free_page(struct ftl *ftl) {
    return ftl->next_free_page++;
}

int ftl_write(struct ftl *ftl, uint64_t lba, void *data) {
    int64_t old_ppa = ftl->l2p_map[lba];
    int64_t new_ppa = get_free_page(ftl);

    nand_write_with_metadata(new_ppa, data, lba);

    log_mapping_change(ftl, lba, old_ppa, new_ppa);

    ftl->l2p_map[lba] = new_ppa;

    if (old_ppa != INVALID_PPA) {
        mark_invalid(ftl, old_ppa);
    }

    return 0;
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

#!/usr/bin/env python3
"""
Reference answer for: Mapping Table Recovery Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int recover_mapping_table(struct ftl *ftl) {
    load_checkpoint(ftl);

    struct log_entry *entry = get_first_log_entry(ftl);
    while (entry != NULL) {
        if (entry->type == MAPPING_UPDATE) {
            // FIX: Verify the physical page still contains valid data for this LBA
            if (is_page_valid(entry->new_ppa) &&
                read_lba_from_oob(entry->new_ppa) == entry->lba) {
                ftl->l2p_map[entry->lba] = entry->new_ppa;
            }
            // Otherwise, the page was erased/reused - skip this log entry
        }
        entry = get_next_log_entry(entry);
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

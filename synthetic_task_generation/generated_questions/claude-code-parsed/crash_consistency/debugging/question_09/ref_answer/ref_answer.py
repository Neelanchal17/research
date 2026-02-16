#!/usr/bin/env python3
"""
Reference answer for: JBD2 Write Cache Flush Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void journal_commit(struct journal *j, struct transaction *txn) {
    /* Write data blocks */
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(j->head + i, txn->blocks[i]);
    }

    /* Flush to ensure data blocks are on disk before commit block */
    fsync_with_cache_flush();

    /* Write commit block */
    write_block(j->head + txn->num_blocks, txn->commit_block);

    /* Flush again to ensure commit block is on disk */
    fsync_with_cache_flush();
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

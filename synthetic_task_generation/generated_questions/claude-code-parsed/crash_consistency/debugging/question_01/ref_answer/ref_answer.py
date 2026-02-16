#!/usr/bin/env python3
"""
Reference answer for: JBD2 struct journal Commit Ordering Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void journal_commit_transaction(struct journal *j, struct transaction *txn) {
    write_block(j->log_head, txn->begin_block);
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(j->log_head + 1 + i, txn->blocks[i]);
    }
    wait_for_completion();
    write_block(j->log_head + 1 + txn->num_blocks, txn->end_block);
    wait_for_completion();
    for (int i = 0; i < txn->num_blocks; i++) {
        write_block(txn->final_addrs[i], txn->blocks[i]);
    }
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

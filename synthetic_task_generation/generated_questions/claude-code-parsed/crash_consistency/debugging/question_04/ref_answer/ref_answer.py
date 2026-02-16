#!/usr/bin/env python3
"""
Reference answer for: JBD2 Circular Log Wraparound Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Track used blocks explicitly to handle full vs empty */
static int used_blocks = 0;

void journal_init(struct journal *j, int start, int size) {
    j->log_start = start;
    j->log_size = size;
    j->head = start;
    j->tail = start;
    used_blocks = 0;
}

int journal_space_available(struct journal *j) {
    return j->log_size - used_blocks;
}

int journal_can_write(struct journal *j, int blocks_needed) {
    return journal_space_available(j) >= blocks_needed;
}

void journal_write(struct journal *j, uint8_t *data, int block_size) {
    if (!journal_can_write(j, 1)) {
        return;
    }

    write_block(j->head, data);
    j->head++;
    used_blocks++;

    /* Handle wraparound */
    if (j->head >= j->log_start + j->log_size) {
        j->head = j->log_start;
    }
}

void journal_checkpoint(struct journal *j, int blocks) {
    j->tail += blocks;
    used_blocks -= blocks;

    /* Handle wraparound */
    if (j->tail >= j->log_start + j->log_size) {
        j->tail = j->log_start + (j->tail - j->log_start - j->log_size);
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

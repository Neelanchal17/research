#!/usr/bin/env python3
"""
Reference answer for: Write Amplification Calculation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void record_host_write(struct wamonitor *m, int pages) {
    m->host_writes += pages;
    m->flash_writes += pages;
}

void record_gc_write(struct wamonitor *m, int pages) {
    m->gc_writes += pages;
    m->flash_writes += pages;  // FIX: GC writes must also count toward flash_writes
}

double get_write_amplification(struct wamonitor *m) {
    if (m->host_writes == 0) return 0;
    return (double)m->flash_writes / m->host_writes;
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

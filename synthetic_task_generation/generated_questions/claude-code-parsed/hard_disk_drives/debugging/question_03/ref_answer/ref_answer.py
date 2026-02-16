#!/usr/bin/env python3
"""
Reference answer for: SCAN Direction Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int get_next(struct scan_scheduler *s) {
    if (s->count == 0) return -1;
    int best = -1, best_idx = -1;
    if (s->direction == 1) {
        for (int i = 0; i < s->count; i++) {
            if (s->pending[i] >= s->head) {
                if (best == -1 || s->pending[i] < best) {
                    best = s->pending[i]; best_idx = i;
                }
            }
        }
        if (best == -1) {
            s->head = s->max_track;
            s->direction = -1;
            return get_next(s);
        }
    } else {
        for (int i = 0; i < s->count; i++) {
            if (s->pending[i] <= s->head) {
                if (best == -1 || s->pending[i] > best) {
                    best = s->pending[i]; best_idx = i;
                }
            }
        }
        if (best == -1) {
            s->head = 0;
            s->direction = 1;
            return get_next(s);
        }
    }
    s->head = best;
    for (int i = best_idx; i < s->count - 1; i++)
        s->pending[i] = s->pending[i + 1];
    s->count--;
    return best;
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

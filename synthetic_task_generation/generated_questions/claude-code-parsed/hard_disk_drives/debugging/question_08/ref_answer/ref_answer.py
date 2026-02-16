#!/usr/bin/env python3
"""
Reference answer for: Request Timeout Race Condition
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void complete_request(struct timeout_mgr *m, int idx) {
    pthread_mutex_lock(&m->lock);
    if (idx >= 0 && idx < m->count) {
        m->requests[idx].completed = 1;
        for (int i = idx; i < m->count - 1; i++)
            m->requests[i] = m->requests[i + 1];
        m->count--;
    }
    pthread_mutex_unlock(&m->lock);
}

int check_timeouts(struct timeout_mgr *m, double current_time, int *timed_out) {
    pthread_mutex_lock(&m->lock);
    int num_timed_out = 0;
    for (int i = 0; i < m->count; i++) {
        if (!m->requests[i].completed) {
            double elapsed = current_time - m->requests[i].submit_time;
            if (elapsed > m->requests[i].timeout_ms) {
                timed_out[num_timed_out++] = i;
            }
        }
    }
    pthread_mutex_unlock(&m->lock);
    return num_timed_out;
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

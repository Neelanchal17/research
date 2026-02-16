#!/usr/bin/env python3
"""
Reference answer for: Request Queue Deadlock
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void submit_request(struct scheduler *s, int track) {
    pthread_mutex_lock(&s->queue_lock);
    if (s->count < MAX_REQ) {
        s->pending[s->count++] = track;
    }
    pthread_mutex_unlock(&s->queue_lock);
    pthread_mutex_lock(&s->process_lock);
    pthread_mutex_unlock(&s->process_lock);
}

int get_next_request(struct scheduler *s) {
    pthread_mutex_lock(&s->queue_lock);
    int result = -1;
    if (s->count > 0) {
        result = s->pending[0];
        for (int i = 0; i < s->count - 1; i++)
            s->pending[i] = s->pending[i + 1];
        s->count--;
    }
    pthread_mutex_unlock(&s->queue_lock);
    return result;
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

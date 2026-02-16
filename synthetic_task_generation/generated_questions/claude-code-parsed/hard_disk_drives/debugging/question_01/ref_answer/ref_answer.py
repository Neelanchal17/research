#!/usr/bin/env python3
"""
Reference answer for: SSTF Starvation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int get_next_request(struct sstf_scheduler *s) {
    if (s->count == 0) return -1;
    int best_idx = 0;
    int best_score = INT_MAX;
    int age_threshold = 50;
    for (int i = 0; i < s->count; i++) { s->age[i]++; }
    for (int i = 0; i < s->count; i++) {
        int distance = abs(s->pending[i] - s->head_position);
        int score = (s->age[i] > age_threshold) ? -s->age[i] : distance;
        if (score < best_score) { best_score = score; best_idx = i; }
    }
    int result = s->pending[best_idx];
    s->head_position = result;
    for (int i = best_idx; i < s->count - 1; i++) {
        s->pending[i] = s->pending[i + 1];
        s->age[i] = s->age[i + 1];
    }
    s->count--;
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

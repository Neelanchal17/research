#!/usr/bin/env python3
"""
Reference answer for: Buffer Overflow in I/O Completion
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void process_completions(struct device *dev) {
    int head = read_reg(dev, CQ_HEAD);
    int tail = read_reg(dev, CQ_TAIL);

    int count = 0;
    while (head != tail && count < MAX_COMPLETIONS) {
        completions[count] = dev->cq[head];
        count++;
        head = (head + 1) % CQ_SIZE;
    }

    for (int i = 0; i < count; i++) {
        handle_completion(&completions[i]);
    }

    write_reg(dev, CQ_HEAD, head);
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

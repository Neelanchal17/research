#!/usr/bin/env python3
"""
Reference answer for: Incorrect I/O Port Address Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
uint8_t read_data(void) {
    return inb(BASE_PORT + DATA_REG);      /* 0x3F8 - OK */
}

uint8_t read_status(void) {
    return inb(BASE_PORT + STATUS_REG);    /* 0x3F9 - OK */
}

void write_control(uint8_t val) {
    outb(BASE_PORT + CONTROL_REG, val);    /* 0x3FA - correct (was * instead of +) */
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

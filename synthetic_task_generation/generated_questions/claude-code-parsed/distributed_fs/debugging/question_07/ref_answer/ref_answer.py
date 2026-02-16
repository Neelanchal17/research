#!/usr/bin/env python3
"""
Reference answer for: Integer Overflow in File Size Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int64_t calculate_read_size(read_request_t *req, uint64_t file_size) {
    // FIX: Use 64-bit integers for all calculations
    if (req->offset >= file_size) {
        return 0;  // At or past EOF
    }

    // Calculate remaining bytes in file using 64-bit arithmetic
    uint64_t remaining = file_size - req->offset;

    // Don't read more than requested
    uint64_t to_read = remaining;
    if (to_read > req->size) {
        to_read = req->size;
    }

    // Cap at maximum read size
    if (to_read > MAX_READ_SIZE) {
        to_read = MAX_READ_SIZE;
    }

    return (int64_t)to_read;
}

read_result_t *prepare_read_buffer(read_request_t *req, uint64_t file_size) {
    int64_t read_size = calculate_read_size(req, file_size);
    if (read_size <= 0) {
        return NULL;
    }

    read_result_t *result = malloc(sizeof(read_result_t));
    result->allocated = read_size;
    result->buffer = malloc(read_size);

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

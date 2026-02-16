#!/usr/bin/env python3
"""
Reference answer for: Missing Error Handling in Network Timeout
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int nfs_write(uint64_t offset, const char *data, size_t count) {
    write_args_t args = {
        .offset = offset,
        .count = count,
        .data = (char *)data
    };
    write_result_t result = {0};  // Initialize result

    int retries = 0;
    int rpc_status;

    do {
        rpc_status = rpc_write(&args, &result);
        if (rpc_status == RPC_SUCCESS) {
            break;
        }
        retries++;
    } while (retries < MAX_RETRIES);

    // FIX: Check if we exhausted retries without success
    if (rpc_status != RPC_SUCCESS) {
        errno = ETIMEDOUT;
        return -1;  // Return error instead of garbage
    }

    // Return bytes written
    return result.bytes_written;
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

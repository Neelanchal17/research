#!/usr/bin/env python3
"""
Reference answer for: Incorrect Idempotency - Operation Not Safe to Retry
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
bool is_duplicate(uint64_t xid) {
    for (int i = 0; i < dup_cache.count; i++) {
        if (dup_cache.records[i].xid == xid) {
            return true;
        }
    }
    return false;
}

void record_operation(uint64_t xid) {
    if (dup_cache.count >= dup_cache.capacity) {
        // Evict oldest entry or expand cache
        dup_cache.count = 0;  // Simple reset for this example
    }
    dup_cache.records[dup_cache.count].xid = xid;
    dup_cache.records[dup_cache.count].timestamp = time(NULL);
    dup_cache.count++;
}

int handle_write_rpc(file_t *file, write_request_t *req, uint64_t xid) {
    // FIX: Check for duplicate request
    if (is_duplicate(xid)) {
        return 0;  // Already processed, skip
    }

    // For append mode, convert to explicit offset BEFORE processing
    uint64_t actual_offset = req->offset;
    if (req->offset == UINT64_MAX) {
        actual_offset = file->current_size;  // Capture current size
    }

    // Create modified request with explicit offset
    write_request_t fixed_req = {
        .offset = actual_offset,
        .length = req->length,
        .data = req->data
    };

    int result = process_write(file, &fixed_req);

    // Record this operation to detect future duplicates
    record_operation(xid);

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

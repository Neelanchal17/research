#!/usr/bin/env python3
"""
Reference answer for: Buffer Overflow in Filename Handling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int nfs_lookup(lookup_context_t *ctx, nfs_filename_t *filename,
               lookup_result_t *result) {
    char full_path[MAX_PATH_LEN];
    char name_buf[MAX_FILENAME_LEN + 1];  // +1 for null terminator

    // FIX: Validate filename length
    if (filename->name_len > MAX_FILENAME_LEN) {
        return -ENAMETOOLONG;
    }

    // FIX: Validate path won't overflow
    size_t current_len = strlen(ctx->current_path);
    // Need: current_path + "/" + filename + null
    if (current_len + 1 + filename->name_len + 1 > MAX_PATH_LEN) {
        return -ENAMETOOLONG;
    }

    // Copy filename to local buffer (now safe)
    memcpy(name_buf, filename->name, filename->name_len);
    name_buf[filename->name_len] = '\\0';

    // Build full path using safe functions
    snprintf(full_path, MAX_PATH_LEN, "%s/%s", ctx->current_path, name_buf);

    // Look up the file
    // ... lookup logic ...

    return 0;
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

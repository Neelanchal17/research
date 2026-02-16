#!/usr/bin/env python3
"""
Reference answer for: Off-by-One Error in File Offset Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int read_file(file_handle_t *fh, char *user_buf, size_t count) {
    size_t total_read = 0;

    while (total_read < count && fh->position < fh->file_size) {
        // Calculate which block we need
        uint64_t block_num = fh->position / BLOCK_SIZE;
        uint64_t block_offset = fh->position % BLOCK_SIZE;

        // Calculate server offset for this block
        uint64_t server_offset = block_num * BLOCK_SIZE;

        // Read the block
        read_buffer_t buf;
        int bytes = rpc_read(server_offset, buf.data, BLOCK_SIZE);
        if (bytes <= 0) break;
        buf.valid_bytes = bytes;

        // Calculate how many bytes to copy from this block
        size_t bytes_in_block = buf.valid_bytes - block_offset;
        size_t to_copy = count - total_read;
        if (to_copy > bytes_in_block) {
            to_copy = bytes_in_block;
        }

        // Copy data to user buffer
        memcpy(user_buf + total_read, buf.data + block_offset, to_copy);

        total_read += to_copy;
        // FIX: Remove the +1 - just advance by bytes copied
        fh->position += to_copy;  // was: fh->position += to_copy + 1;
    }

    return total_read;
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

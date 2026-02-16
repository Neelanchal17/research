#!/usr/bin/env python3
"""
Reference answer for: Addition-Based Checksum
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
uint32_t addition_checksum(const uint8_t *data, size_t len, size_t word_size) {
    uint32_t sum = 0;
    size_t i = 0;

    while (i + word_size <= len) {
        uint32_t word = 0;
        for (size_t j = 0; j < word_size && j < 4; j++) {
            word |= ((uint32_t)data[i + j]) << (8 * j);
        }
        sum += word;
        i += word_size;
    }

    return sum;
}
"""

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())

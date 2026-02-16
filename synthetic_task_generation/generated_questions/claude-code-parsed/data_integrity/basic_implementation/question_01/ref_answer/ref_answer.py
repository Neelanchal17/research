#!/usr/bin/env python3
"""
Reference answer for: XOR Checksum
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
uint32_t xor_checksum(const uint8_t *data, size_t len, size_t chunk_size) {
    uint32_t result = 0;
    size_t i = 0;

    while (i + chunk_size <= len) {
        uint32_t chunk = 0;
        for (size_t j = 0; j < chunk_size && j < 4; j++) {
            chunk |= ((uint32_t)data[i + j]) << (8 * (chunk_size - 1 - j));
        }
        result ^= chunk;
        i += chunk_size;
    }

    return result;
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

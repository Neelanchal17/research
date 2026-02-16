#!/usr/bin/env python3
"""
Reference answer for: Block Integrity Checker
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
void checker_init(struct block_integrity_checker *checker, checksum_func_t func) {
    checker->checksum_func = func;
}

uint32_t checker_store_block(struct block_integrity_checker *checker, const uint8_t *data, size_t len) {
    return checker->checksum_func(data, len);
}

bool checker_verify_block(struct block_integrity_checker *checker, const uint8_t *data, size_t len, uint32_t stored_checksum) {
    uint32_t computed = checker->checksum_func(data, len);
    return computed == stored_checksum;
}

uint32_t checker_detect_corruption(struct block_integrity_checker *checker, const uint8_t *data, size_t len, uint32_t stored_checksum, bool *is_valid) {
    uint32_t computed = checker->checksum_func(data, len);
    *is_valid = (computed == stored_checksum);
    return computed;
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

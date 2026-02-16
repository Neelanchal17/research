#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 02: fsck Recovery Time

Answer Derivation:
    Formulas from code:
    - inode_table_size = 10,000,000 * 256 bytes = 2,560,000,000 bytes
    - inode_table_mb = 2,560,000,000 / (1024 * 1024) = 2441.4 MB
    - inode_table_scan_time = 2441.4 / 200 = 12.2 seconds
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "12"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())

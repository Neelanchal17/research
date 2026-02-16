#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 6: Amortization of Seek Costs

Answer Derivation:
    Amortization of seek costs refers to spreading the fixed cost of a seek operation over more useful work. When FFS uses larger blocks (e.g., 4KB instead of 512 bytes), each seek and rotational delay is followed by transferring 8 times more data. Since seek time is relatively constant regardless of transfer size, transferring more data per seek effectively reduces the per-byte cost of positioning. For sequential file access, fewer total seeks are needed to read the same amount of data, dramatically improving throughput. This is why FFS achieved much better performance than the old UNIX file system.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "A"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

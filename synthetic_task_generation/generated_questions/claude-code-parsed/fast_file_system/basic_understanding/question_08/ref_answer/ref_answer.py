#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 8: Fragment Allocation

Answer Derivation:
    Fragments address internal fragmentation for small files. In FFS:
    - Full blocks are used for most of the file
    - The last block, if not completely filled, can be allocated as fragments
    - For example, a 4.5KB file gets one full 4KB block + 1 fragment (512B-1KB depending on fragment size)

    This prevents wasting nearly a full block for small file tails. If a file grows, fragments can be copied to a full block. The trade-off is more complex allocation logic, but significant space savings for workloads with many small files.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "B"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

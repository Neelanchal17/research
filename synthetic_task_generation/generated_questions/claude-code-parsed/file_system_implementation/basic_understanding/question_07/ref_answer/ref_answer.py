#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 7: Block Size Trade-offs

Answer Derivation:
    Larger blocks cause internal fragmentation:
    - A 100-byte file in a 64KB block wastes ~65,436 bytes
    - With many small files, this waste accumulates significantly
    
    Trade-offs:
    - Large blocks: Better sequential throughput, more waste for small files
    - Small blocks: Less waste, more metadata overhead, more seeks for large files
    
    Most systems use 4KB as a balance.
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

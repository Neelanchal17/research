#!/usr/bin/env python3
"""
Reference answer for: Chunk Size Effects

Answer Derivation:
With larger chunk sizes, small random I/O requests are more likely to fall entirely within a single chunk on a single disk, reducing parallelism. Smaller chunks spread data more finely across disks, allowing small requests to potentially access multiple disks in parallel. However, very small chunks can increase overhead. For large sequential I/O, larger chunks can be beneficial by reducing the coordination overhead across disks.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")

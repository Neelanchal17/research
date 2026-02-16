#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 11

Answer Derivation:
1. TRUE: Page-level allows fine-grained updates without block rewrites
2. TRUE: Block-level has fewer entries (1 per block vs 1 per page)
3. FALSE: Page-level typically has LOWER write amplification for random writes
4. TRUE: Hybrid mapping uses log blocks for writes, data blocks for reads
5. FALSE: Block-level suffers from high WA with small random writes
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "A"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())

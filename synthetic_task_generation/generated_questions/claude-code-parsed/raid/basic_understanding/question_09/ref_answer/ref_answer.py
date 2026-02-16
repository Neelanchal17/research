#!/usr/bin/env python3
"""
Reference answer for: Fail-Stop Fault Model

Answer Derivation:
The fail-stop fault model assumes that a disk either works correctly or completely stops functioning, and that such failures are detectable by the RAID controller. This is an idealized model - in reality, disks can exhibit silent data corruption (latent sector errors) or partial failures. The fail-stop model simplifies RAID design by assuming failures are binary and observable.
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

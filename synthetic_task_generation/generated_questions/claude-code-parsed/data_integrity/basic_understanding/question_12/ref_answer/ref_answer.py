#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 12: Fail-Partial Disk Model

Answer Derivation:
    The fail-stop model assumes disks either work completely or fail entirely. The fail-partial model (more realistic) recognizes that disks can be mostly working but have individual block failures (LSEs or corruption) - a more nuanced view needed for building reliable systems.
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

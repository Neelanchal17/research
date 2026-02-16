#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 6: Disk Scrubbing Purpose

Answer Derivation:
    Disk scrubbing periodically reads all data and verifies checksums to detect corruption early. Without scrubbing, rarely-accessed data might become corrupted on all copies (due to "bit rot") before anyone notices, making recovery impossible.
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

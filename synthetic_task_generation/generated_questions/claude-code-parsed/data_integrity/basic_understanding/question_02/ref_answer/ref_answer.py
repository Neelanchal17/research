#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 2: Silent vs Non-Silent Failures

Answer Derivation:
    LSEs are non-silent: the disk's internal ECC detects the error and returns an error to the host. Block corruption is silent: the disk returns bad data without any indication of a problem, making it much harder to detect.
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

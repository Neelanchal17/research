#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 10: Permission Bits

Answer Derivation:
    Unix permission bits are represented in octal with three digits for owner, group, and others respectively. Each digit is the sum of:
    - 4 (read permission - r)
    - 2 (write permission - w)
    - 1 (execute permission - x)

    For mode 0644:
    - Owner (6): 4+2 = read + write (rw-)
    - Group (4): 4 = read only (r--)
    - Others (4): 4 = read only (r--)

    The leading 0 indicates octal notation. The group has permission value 4, which means read only access. This would display as -rw-r--r-- in ls -l output.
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

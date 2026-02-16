#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 4: lseek() Whence Values

Answer Derivation:
    The lseek() function repositions the file offset. The whence parameter determines the reference point:
    - SEEK_SET: Offset is set to the specified number of bytes from the beginning of the file
    - SEEK_CUR: Offset is set to current location plus the specified offset
    - SEEK_END: Offset is set to the end of the file plus the specified offset

    With SEEK_END, the calculation is: file_size + offset = 1000 + (-100) = 900 bytes from the beginning. The current offset (300) is irrelevant when using SEEK_END since it positions relative to the end of the file.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "C"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 2: Standard File Descriptors

Answer Derivation:
    Unix-like systems reserve the first three file descriptor numbers for standard I/O streams:
    - File descriptor 0: Standard input (stdin) - for reading input
    - File descriptor 1: Standard output (stdout) - for writing normal output
    - File descriptor 2: Standard error (stderr) - for writing error messages

    These are automatically opened for each process and allow programs to communicate with the terminal or be redirected to files/pipes. The number 2 corresponds to stderr.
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

#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 1: File Descriptor Purpose

Answer Derivation:
    A file descriptor is an integer value that acts as a handle or reference to an open file. When a process opens a file using open(), the operating system returns a file descriptor (a non-negative integer) that the process uses for all subsequent operations on that file (read, write, close, etc.). It is maintained in a per-process file descriptor table that maps to the system-wide open file table. File descriptors abstract away the complexity of file management from the application.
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

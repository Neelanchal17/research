#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 3: open() System Call Flags

Answer Derivation:
    The correct combination is O_WRONLY | O_CREAT | O_TRUNC because:
    - O_WRONLY: Opens the file for writing only (as required)
    - O_CREAT: Creates the file if it does not exist (as required)
    - O_TRUNC: Truncates the file to zero length if it already exists (as required)

    Option A uses O_RDONLY which opens for reading only, not writing.
    Option C uses O_APPEND which writes at the end instead of truncating.
    Option D uses O_APPEND instead of O_TRUNC, so it would not truncate existing files.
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

#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 5: fsync() Purpose

Answer Derivation:
    The fsync() system call forces (flushes) all buffered data and metadata associated with a file descriptor to be written to the underlying persistent storage (disk). This provides durability guarantees - after fsync() returns successfully, the data is guaranteed to survive a system crash or power failure. Without fsync(), write() calls may only update in-memory buffers (page cache), and data could be lost if the system crashes before the OS flushes buffers to disk. This is critical for applications that require crash consistency, such as databases.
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

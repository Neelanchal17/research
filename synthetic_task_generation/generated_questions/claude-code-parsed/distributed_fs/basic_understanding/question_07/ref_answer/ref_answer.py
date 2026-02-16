#!/usr/bin/env python3
"""
Reference answer for: AFS Whole-File Caching Strategy
When overwriting a large file, AFS must first fetch the entire file
(which will be overwritten), then write the modified version back.
This is wasteful compared to NFS which can overwrite blocks directly.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    return "C"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())

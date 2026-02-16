#!/usr/bin/env python3
"""
Reference answer for: RPC and Reliable Communication
TCP adds its own ack messages, but RPC already needs timeout/retry.
Using TCP means two layers of acknowledgments - wasteful overhead.
RPC can implement its own reliability on UDP more efficiently.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    return "B"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())

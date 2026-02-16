#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 9: Parameterized Layout

Answer Derivation:
    When reading sequential blocks, after transferring one block, the CPU/disk controller needs time to process the data and issue the next read request. During this time, the disk continues to rotate. If the next logical block is placed immediately adjacent on the platter, the head will have rotated past it and must wait almost a full rotation.

    FFS skips sectors (interleaving) so that by the time the system is ready for the next block, that block is just arriving under the head. The skip amount depends on processing speed and RPM. Modern drives handle this in firmware, making explicit skip parameters less relevant.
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

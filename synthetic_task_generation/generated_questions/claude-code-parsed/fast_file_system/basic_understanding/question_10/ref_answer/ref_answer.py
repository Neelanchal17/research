#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 10: Superblock Redundancy

Answer Derivation:
    The superblock contains critical file system metadata (block size, number of cylinder groups, etc.). If it becomes corrupted (disk error, crash during update), the entire file system becomes unmountable. By storing backup copies in each cylinder group at known offsets, FFS ensures that:
    - fsck can locate an alternate superblock for recovery
    - A single bad sector doesn't render the whole disk useless
    - Different cylinder groups provide physical separation (different disk areas)

    The backups are not used during normal operation - they exist purely for disaster recovery.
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

#!/usr/bin/env python3
"""
Reference answer for: Disk Utilization Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "120%"

DERIVATION = '''
Formulas from code:
- Peak IOPS = 100
- utilization_percent = service_time_ms * iops / 10
- utilization_percent = 12.0 * 100 / 10 = 120%
- Since utilization > 100%, the disk will fall behind during peak
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())

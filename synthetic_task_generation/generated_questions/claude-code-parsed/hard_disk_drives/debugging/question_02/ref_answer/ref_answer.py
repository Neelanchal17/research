#!/usr/bin/env python3
"""
Reference answer for: I/O Time Calculation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
double calculate_io_time(struct disk_params *disk, int block_size_kb) {
    double rotation_time_ms = 60000.0 / disk->rpm;
    double rotational_latency = rotation_time_ms / 2.0;
    double transfer_time = (block_size_kb / 1024.0) / disk->transfer_rate_mbps * 1000.0;
    double total_time = disk->avg_seek_ms + rotational_latency + transfer_time;
    return total_time;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)


if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")

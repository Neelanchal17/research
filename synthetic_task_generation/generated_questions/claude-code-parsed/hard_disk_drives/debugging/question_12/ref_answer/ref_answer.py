#!/usr/bin/env python3
"""
Reference answer for: Disk Statistics Counter Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void record_read(struct disk_stats *s, int track, int bytes) {
    s->read_ops++;
    s->read_bytes += bytes;
    s->total_seek_distance += abs(track - s->last_track);
    s->last_track = track;
}

void record_write(struct disk_stats *s, int track, int bytes) {
    s->write_ops++;
    s->write_bytes += bytes;
    s->total_seek_distance += abs(track - s->last_track);
    s->last_track = track;
}

double get_avg_io_size(struct disk_stats *s) {
    int total_ops = s->read_ops + s->write_ops;
    if (total_ops == 0) return 0.0;
    return (double)(s->read_bytes + s->write_bytes) / total_ops;
}

double get_read_ratio(struct disk_stats *s) {
    int total = s->read_ops + s->write_ops;
    if (total == 0) return 0.0;
    return (double)s->read_ops / total;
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

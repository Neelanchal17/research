#!/usr/bin/env python3
"""
Reference answer for: Zone Bit Recording Capacity Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
uint64_t get_total_sectors(struct zbr_disk *disk) {
    uint64_t total = 0;
    for (int i = 0; i < disk->num_zones; i++) {
        int num_tracks = disk->zones[i].end_track - disk->zones[i].start_track + 1;
        total += num_tracks * disk->zones[i].sectors_per_track;
    }
    return total;
}

uint64_t get_sector_offset(struct zbr_disk *disk, int track) {
    uint64_t offset = 0;
    for (int i = 0; i < disk->num_zones; i++) {
        if (track < disk->zones[i].start_track) break;
        if (track <= disk->zones[i].end_track) {
            offset += (track - disk->zones[i].start_track) * disk->zones[i].sectors_per_track;
            break;
        }
        int num_tracks = disk->zones[i].end_track - disk->zones[i].start_track + 1;
        offset += num_tracks * disk->zones[i].sectors_per_track;
    }
    return offset;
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

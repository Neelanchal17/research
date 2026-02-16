#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID Capacity Integer Overflow Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#define KB (1024ULL)
#define MB (1024ULL * KB)
#define GB (1024ULL * MB)
#define TB (1024ULL * GB)

/* Calculate usable capacity in bytes */
uint64_t calculate_capacity(struct raid_config *cfg) {
    /* Fixed: Use uint64_t throughout to avoid integer overflow */
    uint64_t disk_bytes = (uint64_t)cfg->disk_size_gb * GB;
    uint64_t total_disk_bytes = (uint64_t)cfg->num_disks * disk_bytes;

    switch (cfg->level) {
        case RAID_0:
            return total_disk_bytes;
        case RAID_1:
            return total_disk_bytes / 2;
        case RAID_5:
            return (uint64_t)(cfg->num_disks - 1) * disk_bytes;
        case RAID_6:
            return (uint64_t)(cfg->num_disks - 2) * disk_bytes;
    }
    return 0;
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

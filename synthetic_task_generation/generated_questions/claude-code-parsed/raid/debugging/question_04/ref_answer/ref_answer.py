#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-5 Parity Disk Modulo Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Get parity disk for a given stripe - left-symmetric layout */
int get_parity_disk(struct raid5_config *cfg, int stripe_num) {
    /* Fixed: Parity rotates across ALL disks, not (num_disks - 1) */
    return stripe_num % cfg->num_disks;
}

/* Map logical block to physical disk */
int get_data_disk(struct raid5_config *cfg, int logical_block) {
    int data_disks = cfg->num_disks - 1;
    int stripe = logical_block / data_disks;
    int pos_in_stripe = logical_block % data_disks;
    int parity_disk = get_parity_disk(cfg, stripe);

    /* Data disk: skip parity disk */
    if (pos_in_stripe >= parity_disk) {
        return pos_in_stripe + 1;
    }
    return pos_in_stripe;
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

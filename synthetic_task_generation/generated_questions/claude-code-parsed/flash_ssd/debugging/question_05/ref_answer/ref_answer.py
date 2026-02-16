#!/usr/bin/env python3
"""
Reference answer for: Wear Leveling Data Hotness Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void check_wear_leveling(struct wear_leveler *wl) {
    uint32_t max_ec = 0, min_ec = UINT32_MAX;
    int hot_block = 0, cold_block = 0;

    for (int i = 0; i < wl->num_blocks; i++) {
        if (wl->erase_counts[i] > max_ec) {
            max_ec = wl->erase_counts[i];
            hot_block = i;
        }
        if (wl->erase_counts[i] < min_ec) {
            min_ec = wl->erase_counts[i];
            cold_block = i;
        }
    }

    if (max_ec - min_ec < (uint32_t)wl->threshold) {
        return;
    }

    // FIX: Only swap if data on cold_block is actually cold (low update frequency)
    // This prevents moving hot data to the low-erase-count block
    if (wl->data_update_freq[cold_block] < wl->data_update_freq[hot_block]) {
        swap_data(hot_block, cold_block);
    }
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

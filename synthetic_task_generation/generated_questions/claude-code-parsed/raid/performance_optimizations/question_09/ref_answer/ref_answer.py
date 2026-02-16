#!/usr/bin/env python3
"""
Reference answer for: RAID Hot Data Detection
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void tracker_init(struct hot_tracker *ht) {
    memset(ht, 0, sizeof(struct hot_tracker));
    ht->current_time = 0;
    ht->hot_predictions = 0;
    ht->correct_predictions = 0;
}

void tracker_access(struct hot_tracker *ht, int block) {
    if (block < 0 || block >= NUM_BLOCKS) return;

    ht->current_time++;
    ht->blocks[block].access_count++;
    ht->blocks[block].last_access = ht->current_time;
}

void tracker_identify_hot(struct hot_tracker *ht) {
    /* Find TOP_K blocks with highest access counts */

    /* Reset all hot markers */
    for (int i = 0; i < NUM_BLOCKS; i++) {
        ht->blocks[i].marked_hot = false;
    }

    /* Find top-K by access count */
    for (int k = 0; k < TOP_K; k++) {
        int best = -1;
        int max_count = -1;

        for (int i = 0; i < NUM_BLOCKS; i++) {
            if (!ht->blocks[i].marked_hot &&
                ht->blocks[i].access_count > max_count) {
                max_count = ht->blocks[i].access_count;
                best = i;
            }
        }

        if (best >= 0 && max_count >= HOT_THRESHOLD) {
            ht->blocks[best].marked_hot = true;
            ht->hot_predictions++;
        }
    }
}

bool tracker_is_hot(struct hot_tracker *ht, int block) {
    if (block < 0 || block >= NUM_BLOCKS) return false;
    return ht->blocks[block].marked_hot;
}

double get_prediction_accuracy(struct hot_tracker *ht) {
    if (ht->hot_predictions == 0) return 0.0;
    return (double)ht->correct_predictions / ht->hot_predictions * 100.0;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

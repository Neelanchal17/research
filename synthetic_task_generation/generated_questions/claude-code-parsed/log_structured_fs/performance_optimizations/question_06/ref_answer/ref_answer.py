#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 6: Segment Selection for Hot/Cold Data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void hc_init(HotColdClassifier *hc, uint32_t hot_thresh, uint32_t cold_age) {
    hc->current_time = 0;
    hc->hot_threshold = hot_thresh;
    hc->cold_age = cold_age;
    for (int i = 0; i < MAX_INODES; i++) {
        hc->stats[i].update_count = 0;
        hc->stats[i].last_update = 0;
        hc->stats[i].is_hot = false;
    }
}

void hc_record_update(HotColdClassifier *hc, int inode_num) {
    if (inode_num < 0 || inode_num >= MAX_INODES) return;
    hc->stats[inode_num].update_count++;
    hc->stats[inode_num].last_update = hc->current_time;
    if (hc->stats[inode_num].update_count > hc->hot_threshold) {
        hc->stats[inode_num].is_hot = true;
    }
}

void hc_tick(HotColdClassifier *hc) {
    hc->current_time++;
    /* Check for cold aging */
    for (int i = 0; i < MAX_INODES; i++) {
        if (hc->stats[i].is_hot) {
            if (hc->current_time - hc->stats[i].last_update > hc->cold_age) {
                hc->stats[i].is_hot = false;
                hc->stats[i].update_count = 0;
            }
        }
    }
}

bool hc_is_hot(HotColdClassifier *hc, int inode_num) {
    if (inode_num < 0 || inode_num >= MAX_INODES) return false;
    return hc->stats[inode_num].is_hot;
}

int hc_get_segment_type(HotColdClassifier *hc, int inode_num) {
    /* 0 = cold segment, 1 = hot segment */
    return hc_is_hot(hc, inode_num) ? 1 : 0;
}

int hc_count_hot(HotColdClassifier *hc) {
    int count = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        if (hc->stats[i].is_hot) count++;
    }
    return count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

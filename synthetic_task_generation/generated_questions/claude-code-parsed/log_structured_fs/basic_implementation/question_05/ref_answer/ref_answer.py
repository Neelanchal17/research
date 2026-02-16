#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 5: Segment Cleaner
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void cleaner_init(SegmentCleaner *sc, size_t num_segments, size_t blocks_per_seg) {
    sc->num_segments = num_segments > MAX_SEGMENTS ? MAX_SEGMENTS : num_segments;
    sc->blocks_per_segment = blocks_per_seg;

    for (size_t i = 0; i < MAX_SEGMENTS; i++) {
        sc->segments[i].utilization = 0.0;
        sc->segments[i].age = 0;
        sc->segments[i].is_valid = false;
    }
}

void cleaner_update_segment(SegmentCleaner *sc, int seg_num, double util, uint32_t age) {
    if (seg_num < 0 || (size_t)seg_num >= sc->num_segments) {
        return;
    }
    sc->segments[seg_num].utilization = util;
    sc->segments[seg_num].age = age;
    sc->segments[seg_num].is_valid = true;
}

double cleaner_calc_benefit(SegmentCleaner *sc, int seg_num) {
    if (seg_num < 0 || (size_t)seg_num >= sc->num_segments) {
        return 0.0;
    }

    SegmentInfo *seg = &sc->segments[seg_num];
    if (!seg->is_valid) {
        return 0.0;
    }

    double u = seg->utilization;
    double age = (double)seg->age;

    /* Cost-benefit formula: (1-u)*age/(1+u) */
    return (1.0 - u) * age / (1.0 + u);
}

int cleaner_select_segment(SegmentCleaner *sc, double util_threshold) {
    int best_seg = -1;
    double best_benefit = -1.0;

    for (size_t i = 0; i < sc->num_segments; i++) {
        if (!sc->segments[i].is_valid) {
            continue;
        }

        if (sc->segments[i].utilization >= util_threshold) {
            continue;
        }

        double benefit = cleaner_calc_benefit(sc, (int)i);
        if (benefit > best_benefit) {
            best_benefit = benefit;
            best_seg = (int)i;
        }
    }

    return best_seg;
}

void cleaner_mark_cleaned(SegmentCleaner *sc, int seg_num) {
    if (seg_num < 0 || (size_t)seg_num >= sc->num_segments) {
        return;
    }
    sc->segments[seg_num].utilization = 0.0;
    sc->segments[seg_num].age = 0;
    sc->segments[seg_num].is_valid = false;
}

double cleaner_avg_utilization(SegmentCleaner *sc) {
    double sum = 0.0;
    int count = 0;

    for (size_t i = 0; i < sc->num_segments; i++) {
        if (sc->segments[i].is_valid) {
            sum += sc->segments[i].utilization;
            count++;
        }
    }

    if (count == 0) {
        return 0.0;
    }
    return sum / count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 2: Cleaning Efficiency
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void cleaner_init(CleanerState *cs, int num_segments) {
    cs->num_segments = num_segments;
    for (int i = 0; i < num_segments; i++) {
        cs->segments[i].utilization = 0.0;
        cs->segments[i].age = 0;
        cs->segments[i].is_free = true;
    }
}

void cleaner_set_segment(CleanerState *cs, int seg_id, double util, uint32_t age) {
    if (seg_id >= 0 && seg_id < cs->num_segments) {
        cs->segments[seg_id].utilization = util;
        cs->segments[seg_id].age = age;
        cs->segments[seg_id].is_free = false;
    }
}

double cleaner_calc_score(CleanerState *cs, int seg_id) {
    if (seg_id < 0 || seg_id >= cs->num_segments) {
        return 0.0;
    }
    SegmentMeta *seg = &cs->segments[seg_id];
    if (seg->is_free || seg->utilization >= 1.0) {
        return 0.0;
    }
    /* Cost-benefit formula: (1-u)*age/(1+u) */
    double u = seg->utilization;
    return (1.0 - u) * seg->age / (1.0 + u);
}

int cleaner_select_best(CleanerState *cs) {
    int best_id = -1;
    double best_score = -1.0;

    for (int i = 0; i < cs->num_segments; i++) {
        if (cs->segments[i].is_free) {
            continue;
        }
        double score = cleaner_calc_score(cs, i);
        if (score > best_score) {
            best_score = score;
            best_id = i;
        }
    }
    return best_id;
}

void cleaner_mark_free(CleanerState *cs, int seg_id) {
    if (seg_id >= 0 && seg_id < cs->num_segments) {
        cs->segments[seg_id].is_free = true;
    }
}

double cleaner_avg_utilization(CleanerState *cs) {
    double total = 0.0;
    int count = 0;
    for (int i = 0; i < cs->num_segments; i++) {
        if (!cs->segments[i].is_free) {
            total += cs->segments[i].utilization;
            count++;
        }
    }
    return count > 0 ? total / count : 0.0;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

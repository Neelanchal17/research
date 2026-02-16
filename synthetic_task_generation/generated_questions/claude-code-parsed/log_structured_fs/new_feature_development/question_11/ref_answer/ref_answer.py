#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 11: Cleaning Policy Selection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void policy_init(PolicySelector *ps, int num_segments, CleanPolicy policy) {
    ps->num_segments = num_segments;
    ps->policy = policy;

    for (int i = 0; i < MAX_SEGMENTS; i++) {
        ps->segments[i].utilization = 0.0;
        ps->segments[i].age = 0;
        ps->segments[i].creation_time = 0;
    }
}

void policy_set_segment(PolicySelector *ps, int seg, double util, uint32_t age, uint32_t create) {
    if (seg < 0 || seg >= ps->num_segments) {
        return;
    }

    ps->segments[seg].utilization = util;
    ps->segments[seg].age = age;
    ps->segments[seg].creation_time = create;
}

double policy_calc_score(PolicySelector *ps, int seg) {
    if (seg < 0 || seg >= ps->num_segments) {
        return 0.0;
    }

    SegmentMeta *sm = &ps->segments[seg];

    switch (ps->policy) {
        case POLICY_GREEDY:
            /* Lower utilization = better score (invert for max selection) */
            return 1.0 - sm->utilization;

        case POLICY_COST_BENEFIT:
            /* (1-u) * age / (1+u) */
            if (sm->utilization >= 1.0) {
                return 0.0;
            }
            return (1.0 - sm->utilization) * sm->age / (1.0 + sm->utilization);

        case POLICY_FIFO:
            /* Older creation time = higher score (invert creation_time) */
            /* Use large constant minus creation time */
            return (double)(1000000 - sm->creation_time);

        default:
            return 0.0;
    }
}

int policy_select(PolicySelector *ps) {
    int best = 0;
    double best_score = policy_calc_score(ps, 0);

    for (int i = 1; i < ps->num_segments; i++) {
        double score = policy_calc_score(ps, i);
        if (score > best_score) {
            best_score = score;
            best = i;
        }
    }

    return best;
}

void policy_set_policy(PolicySelector *ps, CleanPolicy policy) {
    ps->policy = policy;
}

CleanPolicy policy_get_policy(PolicySelector *ps) {
    return ps->policy;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

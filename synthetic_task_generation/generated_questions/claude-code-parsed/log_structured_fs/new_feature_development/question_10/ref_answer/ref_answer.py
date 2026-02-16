#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 10: Write Throttling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void throttle_init(WriteThrottle *wt, int total, int high_mark, int low_mark) {
    wt->total_segments = total;
    wt->high_water_mark = high_mark;
    wt->low_water_mark = low_mark;
    wt->free_segments = total;
    wt->is_throttled = false;
    wt->throttle_level = 0;
}

void throttle_update_free(WriteThrottle *wt, int free_count) {
    wt->free_segments = free_count;

    /* Start throttling if below high water mark */
    if (free_count <= wt->high_water_mark) {
        wt->is_throttled = true;

        /* Calculate throttle level based on how far below high mark */
        /* 0 at high_water_mark, 100 at 0 */
        if (free_count <= 0) {
            wt->throttle_level = 100;
        } else {
            wt->throttle_level = 100 - (free_count * 100 / wt->high_water_mark);
        }
    }

    /* Release throttle if above high water mark */
    if (free_count > wt->high_water_mark) {
        wt->is_throttled = false;
        wt->throttle_level = 0;
    }
}

bool throttle_should_delay(WriteThrottle *wt) {
    return wt->is_throttled;
}

int throttle_get_delay(WriteThrottle *wt) {
    if (!wt->is_throttled) {
        return 0;
    }
    /* Delay in microseconds proportional to throttle level */
    /* Max delay = 10000 microseconds (10ms) */
    return wt->throttle_level * 100;
}

bool throttle_is_blocked(WriteThrottle *wt) {
    return wt->throttle_level >= 100 || wt->free_segments <= wt->low_water_mark / 2;
}

int throttle_get_level(WriteThrottle *wt) {
    return wt->throttle_level;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

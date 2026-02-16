#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 1: Adaptive Polling Strategy
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int total_waits = 0;
static int total_poll_time_us = 0;

void poller_init(struct adaptive_poller *p, int min_interval, int max_interval) {
    p->min_interval_us = min_interval;
    p->max_interval_us = max_interval;
    p->current_interval_us = min_interval;
    p->total_polls = 0;
    p->successful_polls = 0;
    total_waits = 0;
    total_poll_time_us = 0;
}

void poller_wait_ready(struct adaptive_poller *p, struct device *dev) {
    int polls_this_wait = 0;

    while (*dev->status_reg == STATUS_BUSY) {
        total_poll_time_us += p->current_interval_us;
        busy_wait_us(p->current_interval_us);
        polls_this_wait++;
        p->total_polls++;
    }

    total_waits++;
    p->successful_polls++;  /* Every completed wait is successful */

    /* Adapt interval based on how many polls it took */
    if (polls_this_wait <= 2) {
        /* Device is fast, decrease interval */
        p->current_interval_us = p->current_interval_us / 2;
        if (p->current_interval_us < p->min_interval_us) {
            p->current_interval_us = p->min_interval_us;
        }
    } else {
        /* Device needs more polls, increase interval to save CPU */
        p->current_interval_us = p->current_interval_us * 2;
        if (p->current_interval_us > p->max_interval_us) {
            p->current_interval_us = p->max_interval_us;
        }
    }
}

double poller_get_efficiency(struct adaptive_poller *p) {
    if (p->total_polls == 0) return 1.0;
    /* Efficiency based on successful waits per poll - scaled to give reasonable values */
    double avg_polls_per_wait = (double)p->total_polls / (total_waits > 0 ? total_waits : 1);
    /* For fast devices (1-2 polls), efficiency should be high (0.7+) */
    /* For slow devices (3-5 polls), efficiency should be medium (0.4-0.7) */
    /* Efficiency = 1 / (1 + (avg_polls - 1) * 0.3) gives reasonable scaling */
    return 1.0 / (1.0 + (avg_polls_per_wait - 1.0) * 0.3);
}

int poller_get_interval(struct adaptive_poller *p) {
    return p->current_interval_us;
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

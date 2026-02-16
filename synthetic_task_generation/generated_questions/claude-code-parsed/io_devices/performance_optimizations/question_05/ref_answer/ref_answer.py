#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 5: Hybrid Polling-Interrupt Strategy
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int recent_fast = 0;
static int recent_slow = 0;

void hybrid_init(struct hybrid_strategy *s, int poll_threshold, int switch_threshold) {
    s->poll_threshold_us = poll_threshold;
    s->switch_threshold = switch_threshold;
    s->total_completions = 0;
    s->poll_completions = 0;
    s->fast_completions = 0;
    s->total_latency_us = 0;
    s->total_poll_time_us = 0;
    s->total_wait_time_us = 0;
    s->prefer_polling = true;  /* Start with polling */
    recent_fast = 0;
    recent_slow = 0;
}

void hybrid_start_io(struct hybrid_strategy *s) {
    /* Reset per-IO state if needed */
}

void hybrid_wait_completion(struct hybrid_strategy *s, struct device *dev) {
    int start = sim_elapsed_us;
    int poll_time = 0;
    int completed_by_poll = 0;

    /* Always try polling first */
    while (sim_elapsed_us - start < s->poll_threshold_us) {
        busy_wait_us(1);
        poll_time++;
        if (sim_elapsed_us >= dev->completion_time_us) {
            sim_status = 1;
            completed_by_poll = 1;
            break;
        }
    }

    if (sim_status == 0) {
        /* Switch to interrupt wait */
        int remaining = dev->completion_time_us - sim_elapsed_us;
        if (remaining > 0) {
            sleep_until_interrupt(remaining);
        }
        sim_status = 1;
    }

    s->total_completions++;
    int total_time = sim_elapsed_us - start;
    s->total_latency_us += total_time;
    s->total_poll_time_us += poll_time;
    s->total_wait_time_us += (total_time - poll_time);

    if (completed_by_poll) {
        s->poll_completions++;
        s->fast_completions++;
        recent_fast++;
        recent_slow = 0;  /* Reset slow counter */
    } else {
        recent_slow++;
        recent_fast = 0;  /* Reset fast counter */
    }

    /* Adapt strategy based on recent completion times */
    if (recent_fast > s->switch_threshold) {
        s->prefer_polling = true;
    }
    if (recent_slow > s->switch_threshold) {
        s->prefer_polling = false;
    }
}

double hybrid_get_poll_ratio(struct hybrid_strategy *s) {
    if (s->total_completions == 0) return 0.0;
    return (double)s->poll_completions / s->total_completions;
}

double hybrid_get_avg_latency(struct hybrid_strategy *s) {
    if (s->total_completions == 0) return 0.0;
    return (double)s->total_latency_us / s->total_completions;
}

double hybrid_get_cpu_efficiency(struct hybrid_strategy *s) {
    if (s->total_latency_us == 0) return 1.0;
    /* Efficiency = time NOT polling / total time */
    return 1.0 - ((double)s->total_poll_time_us / s->total_latency_us);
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

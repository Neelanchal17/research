#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 9: Adaptive Flush Threshold
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void afl_init(AdaptiveFlush *af, double min_thresh, double max_thresh, double initial) {
    af->threshold = initial;
    af->min_threshold = min_thresh;
    af->max_threshold = max_thresh;
    af->write_rate = 0;
    af->writes_this_interval = 0;
    af->interval_count = 0;
}

void afl_record_write(AdaptiveFlush *af) {
    af->writes_this_interval++;
}

void afl_end_interval(AdaptiveFlush *af) {
    af->interval_count++;
    uint32_t current_rate = af->writes_this_interval;

    /* Update average rate */
    if (af->interval_count == 1) {
        af->write_rate = current_rate;
    } else {
        af->write_rate = (af->write_rate + current_rate) / 2;
    }

    /* Adapt threshold based on write rate */
    if (current_rate > 50) {  /* High rate - lower threshold for earlier flush */
        af->threshold -= 0.05;
    } else if (current_rate < 20) {  /* Low rate - raise threshold */
        af->threshold += 0.05;
    }

    /* Clamp to bounds */
    if (af->threshold < af->min_threshold) {
        af->threshold = af->min_threshold;
    }
    if (af->threshold > af->max_threshold) {
        af->threshold = af->max_threshold;
    }

    af->writes_this_interval = 0;
}

bool afl_should_flush(AdaptiveFlush *af, double buffer_level) {
    return buffer_level >= af->threshold;
}

double afl_get_threshold(AdaptiveFlush *af) {
    return af->threshold;
}

double afl_get_avg_rate(AdaptiveFlush *af) {
    return (double)af->write_rate;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

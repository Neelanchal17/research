#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 11: Device Queue Depth Tuning
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void tuner_init(struct qd_tuner *t, int min_qd, int max_qd, int target_latency_us) {
    t->min_qd = min_qd;
    t->max_qd = max_qd;
    t->target_latency_us = target_latency_us;
    t->current_qd = (min_qd + max_qd) / 2;
    t->recommended_qd = t->current_qd;
    t->sample_count = 0;
    t->sample_index = 0;
    t->total_latency_us = 0;
    t->completion_count = 0;
}

void tuner_record_completion(struct qd_tuner *t, int latency_us) {
    /* Store in circular buffer */
    t->latency_samples[t->sample_index] = latency_us;
    t->sample_index = (t->sample_index + 1) % MAX_LATENCY_SAMPLES;
    if (t->sample_count < MAX_LATENCY_SAMPLES) {
        t->sample_count++;
    }

    t->total_latency_us += latency_us;
    t->completion_count++;

    /* Calculate average latency */
    uint64_t sum = 0;
    for (int i = 0; i < t->sample_count; i++) {
        sum += t->latency_samples[i];
    }
    int avg_latency = sum / t->sample_count;

    /* Adjust recommendation based on latency vs target */
    if (avg_latency < t->target_latency_us * 0.5) {
        /* Very low latency - can increase QD */
        t->recommended_qd = t->recommended_qd + 1;
    } else if (avg_latency > t->target_latency_us * 1.5) {
        /* High latency - decrease QD */
        t->recommended_qd = t->recommended_qd - 1;
    }
    /* Near target - stay stable */

    /* Clamp to bounds */
    if (t->recommended_qd < t->min_qd) t->recommended_qd = t->min_qd;
    if (t->recommended_qd > t->max_qd) t->recommended_qd = t->max_qd;
}

int tuner_get_recommended_qd(struct qd_tuner *t) {
    return t->recommended_qd;
}

double tuner_get_p99_latency(struct qd_tuner *t) {
    if (t->sample_count == 0) return 0.0;

    /* Copy and sort samples */
    int sorted[MAX_LATENCY_SAMPLES];
    for (int i = 0; i < t->sample_count; i++) {
        sorted[i] = t->latency_samples[i];
    }

    /* Simple bubble sort for small sample count */
    for (int i = 0; i < t->sample_count - 1; i++) {
        for (int j = i + 1; j < t->sample_count; j++) {
            if (sorted[j] < sorted[i]) {
                int tmp = sorted[i];
                sorted[i] = sorted[j];
                sorted[j] = tmp;
            }
        }
    }

    int p99_index = (t->sample_count * 99) / 100;
    if (p99_index >= t->sample_count) p99_index = t->sample_count - 1;
    return (double)sorted[p99_index];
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

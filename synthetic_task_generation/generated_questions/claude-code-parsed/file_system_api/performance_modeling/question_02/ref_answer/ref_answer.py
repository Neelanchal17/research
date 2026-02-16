#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 02: Buffer Cache Hit Rate Impact

Answer Derivation:
    Formulas from code:
    - cache_hits = 10000 * 0.90 = 9000
    - cache_misses = 10000 - 9000 = 1000
    - hit_time = 9000 * 0.1 = 900 ms
    - miss_time = 1000 * 10 = 10000 ms
    - total_time = (900 + 10000) / 1000 = 10.9 seconds
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_CODE = '''
#include <stdio.h>
#include <time.h>

typedef struct {
    double cache_read_ms;
    double disk_read_ms;
    int num_requests;
    double hit_rate;
} CacheHitModel;

double calculate_total_read_time(CacheHitModel *model) {
    // Calculate cache hits and misses
    double cache_hits = model->num_requests * model->hit_rate;
    double cache_misses = model->num_requests - cache_hits;

    // Calculate times in ms
    double hit_time = cache_hits * model->cache_read_ms;
    double miss_time = cache_misses * model->disk_read_ms;

    // Return total time in seconds
    return (hit_time + miss_time) / 1000.0;
}

int main() {
    clock_t start, end;
    double cpu_time_used;

    CacheHitModel model = {
        .cache_read_ms = 0.1,
        .disk_read_ms = 10.0,
        .num_requests = 10000,
        .hit_rate = 0.90
    };

    start = clock();

    // Run multiple iterations for measurable time
    double result = 0;
    for (int i = 0; i < 100000; i++) {
        result = calculate_total_read_time(&model);
    }

    end = clock();
    cpu_time_used = ((double)(end - start)) / CLOCKS_PER_SEC;

    printf("RESULT=%.6f\\n", result);
    printf("PERF_TIME=%.6f\\n", cpu_time_used);

    return 0;
}
'''


REFERENCE_ANSWER = "10.9"  # Total read time in seconds

def get_reference_answer() -> str:
    """Return the reference answer."""
    return REFERENCE_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=REFERENCE_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())

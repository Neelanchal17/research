#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 2: Add I/O Statistics Collection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void stats_init(struct io_stats *s) {
    s->read_ops = 0;
    s->write_ops = 0;
    s->read_bytes = 0;
    s->write_bytes = 0;
    s->read_errors = 0;
    s->write_errors = 0;
    s->latencies = (uint32_t *)malloc(MAX_LATENCY_SAMPLES * sizeof(uint32_t));
    s->latency_count = 0;
    s->max_samples = MAX_LATENCY_SAMPLES;
    s->start_time_us = get_time_us();
    s->last_op_time_us = s->start_time_us;
}

void stats_destroy(struct io_stats *s) {
    if (s->latencies) {
        free(s->latencies);
        s->latencies = NULL;
    }
}

void stats_record_io(struct io_stats *s, int op_type, uint32_t size,
                     uint32_t latency_us, bool success) {
    if (op_type == OP_READ) {
        s->read_ops++;
        s->read_bytes += size;
        if (!success) s->read_errors++;
    } else {
        s->write_ops++;
        s->write_bytes += size;
        if (!success) s->write_errors++;
    }

    if (s->latency_count < s->max_samples) {
        s->latencies[s->latency_count++] = latency_us;
    }
    s->last_op_time_us = get_time_us();
}

uint64_t stats_get_total_ops(struct io_stats *s) {
    return s->read_ops + s->write_ops;
}

double stats_get_throughput(struct io_stats *s, int op_type) {
    uint64_t elapsed_us = s->last_op_time_us - s->start_time_us;
    if (elapsed_us == 0) return 0.0;

    uint64_t bytes;
    if (op_type == OP_READ) {
        bytes = s->read_bytes;
    } else if (op_type == OP_WRITE) {
        bytes = s->write_bytes;
    } else {
        bytes = s->read_bytes + s->write_bytes;
    }

    return (double)bytes / elapsed_us * 1000000.0;
}

struct latency_stats stats_get_latency(struct io_stats *s, int op_type) {
    struct latency_stats result = {0, 0, 0.0, 0, 0};
    if (s->latency_count == 0) return result;

    /* Copy and sort latencies */
    uint32_t *sorted = (uint32_t *)malloc(s->latency_count * sizeof(uint32_t));
    memcpy(sorted, s->latencies, s->latency_count * sizeof(uint32_t));

    for (int i = 0; i < s->latency_count - 1; i++) {
        for (int j = i + 1; j < s->latency_count; j++) {
            if (sorted[j] < sorted[i]) {
                uint32_t tmp = sorted[i];
                sorted[i] = sorted[j];
                sorted[j] = tmp;
            }
        }
    }

    result.min_us = sorted[0];
    result.max_us = sorted[s->latency_count - 1];

    uint64_t sum = 0;
    for (int i = 0; i < s->latency_count; i++) {
        sum += sorted[i];
    }
    result.avg_us = (double)sum / s->latency_count;
    result.p50_us = sorted[s->latency_count / 2];
    result.p99_us = sorted[(s->latency_count * 99) / 100];

    free(sorted);
    return result;
}

double stats_get_error_rate(struct io_stats *s, int op_type) {
    uint64_t ops, errors;
    if (op_type == OP_READ) {
        ops = s->read_ops;
        errors = s->read_errors;
    } else if (op_type == OP_WRITE) {
        ops = s->write_ops;
        errors = s->write_errors;
    } else {
        ops = s->read_ops + s->write_ops;
        errors = s->read_errors + s->write_errors;
    }
    if (ops == 0) return 0.0;
    return (double)errors / ops;
}

void stats_reset(struct io_stats *s) {
    s->read_ops = 0;
    s->write_ops = 0;
    s->read_bytes = 0;
    s->write_bytes = 0;
    s->read_errors = 0;
    s->write_errors = 0;
    s->latency_count = 0;
    s->start_time_us = get_time_us();
    s->last_op_time_us = s->start_time_us;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

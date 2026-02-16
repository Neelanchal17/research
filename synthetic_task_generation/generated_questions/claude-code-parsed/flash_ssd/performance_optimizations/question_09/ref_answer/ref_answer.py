#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 09
"""

REFERENCE_IMPLEMENTATION = '''
void aop_init(AdaptiveOP *op, int total_blocks, double min_op, double max_op) {
    op->total_blocks = total_blocks;
    op->min_op = min_op;
    op->max_op = max_op;
    op->current_op = (min_op + max_op) / 2.0;
    op->write_ratio = 0.5;
    op->randomness = 0.5;
    op->effective_wa = 2.5;
}

void aop_observe_workload(AdaptiveOP *op, double write_ratio, double randomness) {
    // Exponential moving average
    op->write_ratio = 0.9 * op->write_ratio + 0.1 * write_ratio;
    op->randomness = 0.9 * op->randomness + 0.1 * randomness;
}

double aop_calculate_optimal(AdaptiveOP *op) {
    // More OP needed for write-heavy random workloads
    double workload_factor = op->write_ratio * op->randomness;
    return op->min_op + (op->max_op - op->min_op) * workload_factor;
}

double aop_adjust(AdaptiveOP *op) {
    double optimal = aop_calculate_optimal(op);

    // Gradual adjustment
    double delta = (optimal - op->current_op) * 0.1;
    op->current_op += delta;

    if (op->current_op < op->min_op) op->current_op = op->min_op;
    if (op->current_op > op->max_op) op->current_op = op->max_op;

    // Update effective WA based on current OP
    // More OP reduces WA
    op->effective_wa = 3.0 - (op->current_op - op->min_op) * 3.0;
    if (op->effective_wa < 1.0) op->effective_wa = 1.0;

    return op->current_op;
}

double aop_get_current(AdaptiveOP *op) {
    return op->current_op;
}

double aop_get_effective_wa(AdaptiveOP *op) {
    return op->effective_wa;
}

void aop_destroy(AdaptiveOP *op) {
    // No dynamic memory to free
}
'''

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

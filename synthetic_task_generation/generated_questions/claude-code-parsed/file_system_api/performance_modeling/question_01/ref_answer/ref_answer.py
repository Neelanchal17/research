#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 01: System Call Overhead

Answer Derivation:
    Formulas from code:
    - num_syscalls = 1 * 1024 / 1 = 1024
    - syscall_overhead = 1024 * 1.0 / 1000 = 1.024 ms
    - disk_time = 1 / 100 * 1000 = 10 ms
    - total_time = 1.024 + 10 = 11.024 ms
    - overhead_percentage = 1.024 / 11.024 * 100 = 9.29%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_CODE = '''
#include <stdio.h>
#include <time.h>

typedef struct {
    double syscall_overhead_us;
    double disk_bandwidth_mbs;
    int data_size_mb;
    int write_size_kb;
} SyscallOverheadModel;

double calculate_overhead_percentage(SyscallOverheadModel *model) {
    // Number of system calls
    int num_syscalls = model->data_size_mb * 1024 / model->write_size_kb;

    // Syscall overhead in ms
    double syscall_overhead = num_syscalls * model->syscall_overhead_us / 1000.0;

    // Disk time in ms
    double disk_time = (double)model->data_size_mb / model->disk_bandwidth_mbs * 1000.0;

    // Total time and overhead percentage
    double total_time = syscall_overhead + disk_time;
    return syscall_overhead / total_time * 100.0;
}

int main() {
    clock_t start, end;
    double cpu_time_used;

    SyscallOverheadModel model = {
        .syscall_overhead_us = 1.0,
        .disk_bandwidth_mbs = 100.0,
        .data_size_mb = 1,
        .write_size_kb = 1
    };

    start = clock();

    // Run multiple iterations for measurable time
    double result = 0;
    for (int i = 0; i < 100000; i++) {
        result = calculate_overhead_percentage(&model);
    }

    end = clock();
    cpu_time_used = ((double)(end - start)) / CLOCKS_PER_SEC;

    printf("RESULT=%.6f\\n", result);
    printf("PERF_TIME=%.6f\\n", cpu_time_used);

    return 0;
}
'''


REFERENCE_ANSWER = "9.29"  # The overhead percentage

def get_reference_answer() -> str:
    """Return the reference answer."""
    return REFERENCE_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=REFERENCE_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())

#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 2: Parallel Scrubbing Scheduler

Answer Derivation:
    This implementation provides a parallel disk scrubbing scheduler with:
    1. Time-based throttling (half parallelism during business hours)
    2. Error-based disk prioritization (highest error count first)
    3. Accurate time estimation considering throttling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference C code implementation."""
    return """
/* Initialize the scrub scheduler */
void scrub_scheduler_init(ScrubScheduler *scheduler, int num_disks, int max_parallel) {
    if (scheduler == NULL) return;

    scheduler->num_disks = num_disks;
    scheduler->max_parallel = max_parallel;

    for (int i = 0; i < MAX_DISKS; i++) {
        scheduler->error_counts[i] = 0;
        scheduler->scrubbed[i] = false;
    }
}

/* Get current parallelism based on time of day */
int get_current_parallelism(ScrubScheduler *scheduler, int current_hour) {
    if (scheduler == NULL) return 0;

    /* Business hours: 8am to 6pm (8-17 inclusive, meaning hour < 18) */
    if (current_hour >= 8 && current_hour < 18) {
        return scheduler->max_parallel / 2;
    }
    return scheduler->max_parallel;
}

/* Record an error for a specific disk */
void record_disk_error(ScrubScheduler *scheduler, int disk_id) {
    if (scheduler == NULL) return;
    if (disk_id < 0 || disk_id >= scheduler->num_disks) return;

    scheduler->error_counts[disk_id]++;
}

/* Get the next disk to scrub (highest error count among unscrubbed) */
int get_next_disk_to_scrub(ScrubScheduler *scheduler) {
    if (scheduler == NULL) return -1;

    int best_disk = -1;
    int max_errors = -1;

    for (int i = 0; i < scheduler->num_disks; i++) {
        if (!scheduler->scrubbed[i]) {
            if (scheduler->error_counts[i] > max_errors) {
                max_errors = scheduler->error_counts[i];
                best_disk = i;
            }
        }
    }

    return best_disk;
}

/* Mark a disk as scrubbed */
void mark_disk_scrubbed(ScrubScheduler *scheduler, int disk_id) {
    if (scheduler == NULL) return;
    if (disk_id < 0 || disk_id >= scheduler->num_disks) return;

    scheduler->scrubbed[disk_id] = true;
}

/* Calculate estimated total scrub time */
double calculate_estimated_time(ScrubScheduler *scheduler, double hours_per_disk) {
    if (scheduler == NULL || hours_per_disk <= 0) return 0.0;

    int disks_remaining = 0;
    for (int i = 0; i < scheduler->num_disks; i++) {
        if (!scheduler->scrubbed[i]) {
            disks_remaining++;
        }
    }

    if (disks_remaining == 0) return 0.0;

    /* Calculate effective disks processed per day:
     * Business hours (10h): parallelism = max/2
     * Off-peak (14h): parallelism = max
     *
     * Disks per day = (10 / hours_per_disk) * (max/2) + (14 / hours_per_disk) * max
     *               = (10 * max/2 + 14 * max) / hours_per_disk
     *               = (5 * max + 14 * max) / hours_per_disk
     *               = (19 * max) / hours_per_disk
     */
    double max_p = (double)scheduler->max_parallel;
    double disks_per_day = (10.0 / hours_per_disk) * (max_p / 2.0) +
                           (14.0 / hours_per_disk) * max_p;

    double days_needed = (double)disks_remaining / disks_per_day;
    return days_needed * 24.0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

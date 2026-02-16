#!/usr/bin/env python3
"""
Reference answer for: Request Anticipation Algorithm
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void anticipatory_init(struct anticipatory_scheduler *sched, double wait_threshold_ms) {
    sched->num_requests = 0;
    sched->wait_threshold_ms = wait_threshold_ms;
    sched->min_sequential_count = 3;
    for (int i = 0; i < MAX_PROCESSES; i++) {
        sched->patterns[i].history_count = 0;
    }
}

void anticipatory_add_request(struct anticipatory_scheduler *sched, int track, int process_id) {
    if (sched->num_requests >= MAX_REQUESTS) return;
    sched->requests[sched->num_requests].track = track;
    sched->requests[sched->num_requests].process_id = process_id;
    sched->num_requests++;
}

int anticipatory_should_wait(struct anticipatory_scheduler *sched, int last_track, int last_process_id) {
    if (last_process_id < 0 || last_process_id >= MAX_PROCESSES) return 0;

    struct process_pattern *pattern = &sched->patterns[last_process_id];

    /* Need enough history to detect pattern */
    if (pattern->history_count < sched->min_sequential_count) {
        return 0;
    }

    /* Check if recent accesses are sequential */
    int check_count = sched->min_sequential_count;
    int start_idx = pattern->history_count - check_count;

    for (int i = start_idx + 1; i < pattern->history_count; i++) {
        int diff = abs(pattern->recent_tracks[i] - pattern->recent_tracks[i - 1]);
        if (diff != 1) {
            return 0;  /* Not sequential */
        }
    }

    return 1;  /* Sequential pattern detected */
}

void anticipatory_update_patterns(struct anticipatory_scheduler *sched, int process_id, int track) {
    if (process_id < 0 || process_id >= MAX_PROCESSES) return;

    struct process_pattern *pattern = &sched->patterns[process_id];

    /* Shift history if full */
    if (pattern->history_count >= HISTORY_SIZE) {
        for (int i = 0; i < HISTORY_SIZE - 1; i++) {
            pattern->recent_tracks[i] = pattern->recent_tracks[i + 1];
        }
        pattern->history_count = HISTORY_SIZE - 1;
    }

    pattern->recent_tracks[pattern->history_count] = track;
    pattern->history_count++;
}

void anticipatory_get_next(struct anticipatory_scheduler *sched, int current_track,
                           int *next_track, int *next_process_id) {
    if (sched->num_requests == 0) {
        *next_track = -1;
        *next_process_id = -1;
        return;
    }

    /* SSTF-like selection: find closest request */
    int best_idx = 0;
    int best_distance = abs(sched->requests[0].track - current_track);

    for (int i = 1; i < sched->num_requests; i++) {
        int distance = abs(sched->requests[i].track - current_track);
        if (distance < best_distance) {
            best_distance = distance;
            best_idx = i;
        }
    }

    *next_track = sched->requests[best_idx].track;
    *next_process_id = sched->requests[best_idx].process_id;

    /* Remove the selected request */
    for (int i = best_idx; i < sched->num_requests - 1; i++) {
        sched->requests[i] = sched->requests[i + 1];
    }
    sched->num_requests--;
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

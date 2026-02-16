#!/usr/bin/env python3
"""
Reference answer for: Workload-Adaptive Scheduler
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void adaptive_init(struct adaptive_scheduler *sched) {
    memset(sched, 0, sizeof(struct adaptive_scheduler));
    sched->request_count = 0;
    sched->history_count = 0;
    sched->sequential_count = 0;
    sched->strategy_switches = 0;
    strcpy(sched->current_strategy, "sstf");
    sched->direction_up = true;
}

void adaptive_add_request(struct adaptive_scheduler *sched, int track) {
    if (sched->request_count < MAX_REQUESTS) {
        sched->requests[sched->request_count++] = track;
    }

    /* Update history and check for sequential access */
    if (sched->history_count > 0) {
        int prev = sched->access_history[sched->history_count - 1];
        if (abs(track - prev) <= 2) {
            sched->sequential_count++;
        }
    }

    if (sched->history_count < HISTORY_SIZE) {
        sched->access_history[sched->history_count++] = track;
    } else {
        /* Shift history */
        for (int i = 0; i < HISTORY_SIZE - 1; i++) {
            sched->access_history[i] = sched->access_history[i + 1];
        }
        sched->access_history[HISTORY_SIZE - 1] = track;
    }
}

const char *adaptive_detect_pattern(struct adaptive_scheduler *sched) {
    if (sched->history_count < 3) {
        return "unknown";
    }

    /* Count sequential accesses */
    int seq_count = 0;
    for (int i = 1; i < sched->history_count; i++) {
        if (abs(sched->access_history[i] - sched->access_history[i - 1]) <= 2) {
            seq_count++;
        }
    }

    double ratio = (double)seq_count / (sched->history_count - 1);

    const char *new_pattern;
    const char *new_strategy;

    if (ratio >= 0.7) {
        new_pattern = "sequential";
        new_strategy = "scan";
    } else {
        new_pattern = "random";
        new_strategy = "sstf";
    }

    /* Check for strategy switch */
    if (strcmp(sched->current_strategy, new_strategy) != 0) {
        strcpy(sched->current_strategy, new_strategy);
        sched->strategy_switches++;
    }

    return new_pattern;
}

int adaptive_get_next_request(struct adaptive_scheduler *sched, int current_track) {
    if (sched->request_count == 0) {
        return -1;
    }

    int best_idx = 0;

    if (strcmp(sched->current_strategy, "scan") == 0) {
        /* SCAN - sort and serve in order */
        for (int i = 0; i < sched->request_count - 1; i++) {
            for (int j = i + 1; j < sched->request_count; j++) {
                if (sched->requests[i] > sched->requests[j]) {
                    int tmp = sched->requests[i];
                    sched->requests[i] = sched->requests[j];
                    sched->requests[j] = tmp;
                }
            }
        }
        best_idx = 0;
    } else {
        /* SSTF - closest track */
        int best_dist = abs(sched->requests[0] - current_track);
        for (int i = 1; i < sched->request_count; i++) {
            int dist = abs(sched->requests[i] - current_track);
            if (dist < best_dist) {
                best_dist = dist;
                best_idx = i;
            }
        }
    }

    int result = sched->requests[best_idx];

    /* Remove from queue */
    for (int i = best_idx; i < sched->request_count - 1; i++) {
        sched->requests[i] = sched->requests[i + 1];
    }
    sched->request_count--;

    return result;
}

int adaptive_get_strategy_switches(struct adaptive_scheduler *sched) {
    return sched->strategy_switches;
}

const char *adaptive_get_current_strategy(struct adaptive_scheduler *sched) {
    return sched->current_strategy;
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

#!/usr/bin/env python3
"""
Reference answer for: Seek Profile Optimizer
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void profiler_init(struct seek_profiler *prof) {
    memset(prof, 0, sizeof(struct seek_profiler));
    prof->sample_count = 0;
    prof->default_time_per_track = 0.01;
}

static int find_sample(struct seek_profiler *prof, int distance) {
    for (int i = 0; i < prof->sample_count; i++) {
        if (prof->samples[i].distance == distance) {
            return i;
        }
    }
    return -1;
}

void profiler_record_seek(struct seek_profiler *prof, int from_track, int to_track, double time_ms) {
    int distance = abs(to_track - from_track);

    int idx = find_sample(prof, distance);

    if (idx >= 0) {
        /* Update existing sample with running average */
        double total = prof->samples[idx].time_ms * prof->samples[idx].count;
        prof->samples[idx].count++;
        prof->samples[idx].time_ms = (total + time_ms) / prof->samples[idx].count;
    } else if (prof->sample_count < MAX_SAMPLES) {
        /* Add new sample */
        prof->samples[prof->sample_count].distance = distance;
        prof->samples[prof->sample_count].time_ms = time_ms;
        prof->samples[prof->sample_count].count = 1;
        prof->sample_count++;
    }
}

double profiler_predict_seek_time(struct seek_profiler *prof, int from_track, int to_track) {
    int distance = abs(to_track - from_track);

    if (distance == 0) return 0.0;

    /* Check for exact match */
    int idx = find_sample(prof, distance);
    if (idx >= 0) {
        return prof->samples[idx].time_ms;
    }

    /* No samples, use default */
    if (prof->sample_count == 0) {
        return distance * prof->default_time_per_track;
    }

    /* Find surrounding distances for interpolation */
    int lower_idx = -1;
    int upper_idx = -1;
    int lower_dist = -1;
    int upper_dist = 0x7FFFFFFF;

    for (int i = 0; i < prof->sample_count; i++) {
        int d = prof->samples[i].distance;
        if (d <= distance && d > lower_dist) {
            lower_dist = d;
            lower_idx = i;
        }
        if (d >= distance && d < upper_dist) {
            upper_dist = d;
            upper_idx = i;
        }
    }

    if (lower_idx < 0 && upper_idx >= 0) {
        return prof->samples[upper_idx].time_ms;
    }
    if (upper_idx < 0 && lower_idx >= 0) {
        return prof->samples[lower_idx].time_ms;
    }
    if (lower_idx == upper_idx) {
        return prof->samples[lower_idx].time_ms;
    }

    /* Linear interpolation */
    double lower_time = prof->samples[lower_idx].time_ms;
    double upper_time = prof->samples[upper_idx].time_ms;
    double ratio = (double)(distance - lower_dist) / (upper_dist - lower_dist);

    return lower_time + ratio * (upper_time - lower_time);
}

int profiler_optimize_path(struct seek_profiler *prof, int start_track, const int *targets, int num_targets, int *out_path) {
    if (num_targets == 0) return 0;

    /* Copy targets to working array */
    int remaining[256];
    bool used[256] = {false};

    for (int i = 0; i < num_targets && i < 256; i++) {
        remaining[i] = targets[i];
    }

    int path_len = 0;
    int current = start_track;

    while (path_len < num_targets) {
        int best_idx = -1;
        double best_time = 1e30;

        for (int i = 0; i < num_targets; i++) {
            if (!used[i]) {
                double time = profiler_predict_seek_time(prof, current, remaining[i]);
                if (time < best_time) {
                    best_time = time;
                    best_idx = i;
                }
            }
        }

        if (best_idx < 0) break;

        used[best_idx] = true;
        out_path[path_len++] = remaining[best_idx];
        current = remaining[best_idx];
    }

    return path_len;
}

int profiler_get_sample_count(struct seek_profiler *prof) {
    return prof->sample_count;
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

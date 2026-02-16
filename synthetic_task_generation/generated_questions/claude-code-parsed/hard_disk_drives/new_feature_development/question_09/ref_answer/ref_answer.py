#!/usr/bin/env python3
"""
Reference answer for: Disk Workload Analyzer
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void analyzer_init(DiskWorkloadAnalyzer *a, int window_size) {
    memset(a, 0, sizeof(DiskWorkloadAnalyzer));
    a->window_size = window_size;
    a->last_track = -1;
}

void analyzer_record_io(DiskWorkloadAnalyzer *a, int sector, bool is_read, int size_bytes) {
    /* Record in history */
    if (a->history_count < MAX_HISTORY) {
        a->history[a->history_count].track = sector;
        a->history[a->history_count].is_read = is_read;
        a->history[a->history_count].size_bytes = size_bytes;
        a->history_count++;
    }

    /* Track access counts */
    if (sector >= 0 && sector < MAX_TRACKS) {
        a->track_counts[sector]++;
    }

    /* Track read/write */
    if (is_read) {
        a->read_count++;
    } else {
        a->write_count++;
    }

    /* Track sequentiality */
    if (a->last_track >= 0) {
        a->total_seeks++;
        int diff = sector - a->last_track;
        if (diff < 0) diff = -diff;
        if (diff <= 1) {
            a->sequential_count++;
        }
    }
    a->last_track = sector;
}

int analyzer_get_pattern(DiskWorkloadAnalyzer *a) {
    if (a->history_count < 10) {
        return PATTERN_MIXED;
    }

    if (a->total_seeks == 0) {
        return PATTERN_SEQUENTIAL;
    }

    float seq_ratio = (float)a->sequential_count / (float)a->total_seeks;

    if (seq_ratio > 0.7f) {
        return PATTERN_SEQUENTIAL;
    } else if (seq_ratio < 0.2f) {
        return PATTERN_RANDOM;
    } else {
        /* Check for strided pattern */
        if (a->history_count >= 3) {
            int stride_consistent = 1;
            int first_stride = a->history[1].track - a->history[0].track;
            for (int i = 2; i < a->history_count && i < 20; i++) {
                int stride = a->history[i].track - a->history[i-1].track;
                if (stride != first_stride) {
                    stride_consistent = 0;
                    break;
                }
            }
            if (stride_consistent && first_stride != 0) {
                return PATTERN_STRIDED;
            }
        }
        return PATTERN_MIXED;
    }
}

float analyzer_get_read_write_ratio(DiskWorkloadAnalyzer *a) {
    int total = a->read_count + a->write_count;
    if (total == 0) {
        return 0.5f;
    }
    return (float)a->read_count / (float)total;
}

int analyzer_get_hot_tracks(DiskWorkloadAnalyzer *a, HotTrack *out, int count) {
    /* Simple selection sort to find top N */
    int found = 0;
    int used[MAX_TRACKS] = {0};

    for (int n = 0; n < count && n < MAX_TRACKS; n++) {
        int max_count = -1;
        int max_track = -1;

        for (int i = 0; i < MAX_TRACKS; i++) {
            if (!used[i] && a->track_counts[i] > max_count) {
                max_count = a->track_counts[i];
                max_track = i;
            }
        }

        if (max_track >= 0 && max_count > 0) {
            out[found].track = max_track;
            out[found].access_count = max_count;
            used[max_track] = 1;
            found++;
        }
    }

    return found;
}

const char* analyzer_recommend_scheduler(DiskWorkloadAnalyzer *a) {
    int pattern = analyzer_get_pattern(a);
    switch (pattern) {
        case PATTERN_SEQUENTIAL:
            return "FCFS";
        case PATTERN_RANDOM:
            return "SSTF";
        case PATTERN_STRIDED:
            return "SCAN";
        default:
            return "SCAN";
    }
}

void analyzer_reset(DiskWorkloadAnalyzer *a) {
    int window = a->window_size;
    memset(a, 0, sizeof(DiskWorkloadAnalyzer));
    a->window_size = window;
    a->last_track = -1;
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

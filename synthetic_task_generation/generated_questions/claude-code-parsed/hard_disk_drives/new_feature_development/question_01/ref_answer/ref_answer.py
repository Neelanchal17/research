#!/usr/bin/env python3
"""
Reference answer for: Add I/O Statistics Tracking
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void disk_stats_init(DiskSchedulerStats *sched, int num_tracks, int rpm, float avg_seek_ms) {
    sched->num_tracks = num_tracks;
    sched->rpm = rpm;
    sched->avg_seek_ms = avg_seek_ms;
    sched->next_id = 0;
    sched->last_track = 0;
    sched->read_count = 0;
    sched->write_count = 0;
    sched->total_bytes = 0;
    sched->latency_count = 0;
    sched->seek_count = 0;
    memset(sched->pending_valid, 0, sizeof(sched->pending_valid));
}

int disk_stats_submit_io(DiskSchedulerStats *sched, int track, int sector, bool is_read, int size_kb) {
    int req_id = sched->next_id;
    if (req_id >= MAX_PENDING) {
        return -1;
    }
    sched->next_id++;

    sched->pending[req_id].track = track;
    sched->pending[req_id].sector = sector;
    sched->pending[req_id].is_read = is_read;
    sched->pending[req_id].size_kb = size_kb;
    sched->pending_valid[req_id] = true;

    /* Track seek distance */
    int seek_dist = abs(track - sched->last_track);
    if (sched->seek_count < MAX_LATENCIES) {
        sched->seek_distances[sched->seek_count++] = seek_dist;
    }
    sched->last_track = track;

    return req_id;
}

void disk_stats_complete_io(DiskSchedulerStats *sched, int request_id, float actual_time_ms) {
    if (request_id < 0 || request_id >= MAX_PENDING || !sched->pending_valid[request_id]) {
        return;
    }

    IORequest *req = &sched->pending[request_id];

    /* Update latency */
    if (sched->latency_count < MAX_LATENCIES) {
        sched->latencies[sched->latency_count++] = actual_time_ms;
    }

    /* Update bytes */
    sched->total_bytes += req->size_kb * 1024;

    /* Update read/write counts */
    if (req->is_read) {
        sched->read_count++;
    } else {
        sched->write_count++;
    }

    sched->pending_valid[request_id] = false;
}

static int compare_float(const void *a, const void *b) {
    float fa = *(const float *)a;
    float fb = *(const float *)b;
    if (fa < fb) return -1;
    if (fa > fb) return 1;
    return 0;
}

IOStats disk_stats_get_stats(DiskSchedulerStats *sched) {
    IOStats stats = {0};

    stats.total_ios = sched->read_count + sched->write_count;
    stats.read_ios = sched->read_count;
    stats.write_ios = sched->write_count;
    stats.total_bytes = sched->total_bytes;
    stats.iops = stats.total_ios;

    /* Calculate average latency */
    if (sched->latency_count > 0) {
        float sum = 0;
        for (int i = 0; i < sched->latency_count; i++) {
            sum += sched->latencies[i];
        }
        stats.avg_latency_ms = sum / sched->latency_count;

        /* Calculate percentiles - need to sort a copy */
        float *sorted = (float *)malloc(sched->latency_count * sizeof(float));
        memcpy(sorted, sched->latencies, sched->latency_count * sizeof(float));
        qsort(sorted, sched->latency_count, sizeof(float), compare_float);

        int p50_idx = sched->latency_count / 2;
        int p99_idx = (int)(sched->latency_count * 0.99);
        if (p99_idx >= sched->latency_count) p99_idx = sched->latency_count - 1;

        stats.p50_latency = sorted[p50_idx];
        stats.p99_latency = sorted[p99_idx];
        free(sorted);
    }

    /* Calculate average seek distance */
    if (sched->seek_count > 0) {
        float sum = 0;
        for (int i = 0; i < sched->seek_count; i++) {
            sum += sched->seek_distances[i];
        }
        stats.avg_seek_distance = sum / sched->seek_count;
    }

    /* Calculate throughput */
    if (stats.total_ios > 0) {
        stats.throughput_mbps = (float)stats.total_bytes / (1024.0 * 1024.0);
    }

    return stats;
}

void disk_stats_reset(DiskSchedulerStats *sched) {
    sched->read_count = 0;
    sched->write_count = 0;
    sched->total_bytes = 0;
    sched->latency_count = 0;
    sched->seek_count = 0;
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

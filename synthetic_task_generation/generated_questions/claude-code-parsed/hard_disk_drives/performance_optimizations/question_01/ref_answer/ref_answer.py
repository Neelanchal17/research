#!/usr/bin/env python3
"""
Reference answer for: Optimized Disk I/O Scheduler
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void scheduler_init(struct disk_scheduler *sched, int num_tracks, int rpm) {
    sched->num_requests = 0;
    sched->num_tracks = num_tracks;
    sched->rpm = rpm;
    sched->seek_time_per_track_ms = 0.01;
    sched->rotation_time_ms = 60000.0 / rpm;
}

void scheduler_add_request(struct disk_scheduler *sched, int track, int sector, double deadline) {
    if (sched->num_requests >= MAX_REQUESTS) return;
    sched->requests[sched->num_requests].track = track;
    sched->requests[sched->num_requests].sector = sector;
    sched->requests[sched->num_requests].deadline = deadline;
    sched->requests[sched->num_requests].arrival_time = 0;
    sched->num_requests++;
}

static double calculate_access_time(struct disk_scheduler *sched,
                                    int cur_track, int cur_sector,
                                    int target_track, int target_sector) {
    int seek_distance = abs(target_track - cur_track);
    double seek_time = seek_distance * sched->seek_time_per_track_ms;
    int sector_diff = (target_sector - cur_sector + SECTORS_PER_TRACK) % SECTORS_PER_TRACK;
    double rotational_latency = (sector_diff / (double)SECTORS_PER_TRACK) * sched->rotation_time_ms;
    return seek_time + rotational_latency;
}

void scheduler_get_next(struct disk_scheduler *sched, int current_track, int current_sector,
                        int *next_track, int *next_sector) {
    if (sched->num_requests == 0) {
        *next_track = -1;
        *next_sector = -1;
        return;
    }
    *next_track = sched->requests[0].track;
    *next_sector = sched->requests[0].sector;
}

static int compare_by_deadline(const void *a, const void *b) {
    const struct disk_request *ra = (const struct disk_request *)a;
    const struct disk_request *rb = (const struct disk_request *)b;
    double da = ra->deadline > 0 ? ra->deadline : 1e9;
    double db = rb->deadline > 0 ? rb->deadline : 1e9;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

void scheduler_process_all(struct disk_scheduler *sched, int start_track, int start_sector,
                           struct scheduler_stats *stats) {
    int current_track = start_track;
    int current_sector = start_sector;
    double total_time = 0.0;
    int total_seek_distance = 0;
    int deadline_misses = 0;

    /* Sort by deadline (EDF) */
    qsort(sched->requests, sched->num_requests, sizeof(struct disk_request), compare_by_deadline);

    while (sched->num_requests > 0) {
        struct disk_request req = sched->requests[0];

        double access_time = calculate_access_time(sched, current_track, current_sector,
                                                    req.track, req.sector);

        total_seek_distance += abs(req.track - current_track);
        total_time += access_time;

        if (req.deadline > 0 && total_time > req.deadline) {
            deadline_misses++;
        }

        current_track = req.track;
        int sectors_rotated = (int)((access_time / sched->rotation_time_ms) * SECTORS_PER_TRACK);
        current_sector = (req.sector + sectors_rotated) % SECTORS_PER_TRACK;

        /* Remove processed request */
        for (int i = 0; i < sched->num_requests - 1; i++) {
            sched->requests[i] = sched->requests[i + 1];
        }
        sched->num_requests--;
    }

    stats->total_time = total_time;
    stats->total_seek_distance = total_seek_distance;
    stats->deadline_misses = deadline_misses;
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

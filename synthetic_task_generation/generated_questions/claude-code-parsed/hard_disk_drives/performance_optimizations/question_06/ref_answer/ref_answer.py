#!/usr/bin/env python3
"""
Reference answer for: SPTF (Shortest Positioning Time First) Scheduler
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void sptf_init(struct sptf_scheduler *sched, int rpm, int num_tracks,
               int sectors_per_track, double seek_time_per_track_ms) {
    sched->num_requests = 0;
    sched->rpm = rpm;
    sched->num_tracks = num_tracks;
    sched->sectors_per_track = sectors_per_track;
    sched->seek_time_per_track_ms = seek_time_per_track_ms;
    sched->rotation_time_ms = 60000.0 / rpm;
    sched->time_per_sector_ms = sched->rotation_time_ms / sectors_per_track;
}

void sptf_add_request(struct sptf_scheduler *sched, int track, int sector) {
    if (sched->num_requests >= MAX_REQUESTS) return;
    sched->requests[sched->num_requests].track = track;
    sched->requests[sched->num_requests].sector = sector;
    sched->num_requests++;
}

double sptf_calculate_positioning_time(struct sptf_scheduler *sched,
                                        int from_track, int from_sector,
                                        int to_track, int to_sector) {
    /* Calculate seek time */
    int seek_distance = abs(to_track - from_track);
    double seek_time = seek_distance * sched->seek_time_per_track_ms;

    /* Calculate which sector the head is at after seek */
    int sectors_passed_during_seek = (int)(seek_time / sched->time_per_sector_ms) % sched->sectors_per_track;
    int sector_after_seek = (from_sector + sectors_passed_during_seek) % sched->sectors_per_track;

    /* Calculate rotational latency */
    int sector_diff = (to_sector - sector_after_seek + sched->sectors_per_track) % sched->sectors_per_track;
    double rotation_time = sector_diff * sched->time_per_sector_ms;

    return seek_time + rotation_time;
}

void sptf_get_next(struct sptf_scheduler *sched, int current_track, int current_sector,
                   int *next_track, int *next_sector) {
    if (sched->num_requests == 0) {
        *next_track = -1;
        *next_sector = -1;
        return;
    }

    int best_idx = 0;
    double best_time = sptf_calculate_positioning_time(sched, current_track, current_sector,
                                                        sched->requests[0].track,
                                                        sched->requests[0].sector);

    for (int i = 1; i < sched->num_requests; i++) {
        double pos_time = sptf_calculate_positioning_time(sched, current_track, current_sector,
                                                           sched->requests[i].track,
                                                           sched->requests[i].sector);
        if (pos_time < best_time) {
            best_time = pos_time;
            best_idx = i;
        }
    }

    *next_track = sched->requests[best_idx].track;
    *next_sector = sched->requests[best_idx].sector;

    /* Remove the selected request */
    for (int i = best_idx; i < sched->num_requests - 1; i++) {
        sched->requests[i] = sched->requests[i + 1];
    }
    sched->num_requests--;
}

void sptf_process_all(struct sptf_scheduler *sched, int start_track, int start_sector,
                      struct sptf_stats *stats) {
    int current_track = start_track;
    int current_sector = start_sector;
    double total_positioning_time = 0.0;
    int total_seek_distance = 0;
    int requests_processed = 0;

    while (sched->num_requests > 0) {
        int next_track, next_sector;
        sptf_get_next(sched, current_track, current_sector, &next_track, &next_sector);

        if (next_track < 0) break;

        double pos_time = sptf_calculate_positioning_time(sched, current_track, current_sector,
                                                           next_track, next_sector);
        total_positioning_time += pos_time;
        total_seek_distance += abs(next_track - current_track);
        requests_processed++;

        /* Update current position */
        current_track = next_track;
        /* Estimate sector after access */
        int sectors_elapsed = (int)(pos_time / sched->time_per_sector_ms);
        current_sector = (next_sector + sectors_elapsed + 1) % sched->sectors_per_track;
    }

    stats->total_positioning_time = total_positioning_time;
    stats->total_seek_distance = total_seek_distance;
    if (requests_processed > 0) {
        stats->avg_positioning_time = total_positioning_time / requests_processed;
    } else {
        stats->avg_positioning_time = 0.0;
    }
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

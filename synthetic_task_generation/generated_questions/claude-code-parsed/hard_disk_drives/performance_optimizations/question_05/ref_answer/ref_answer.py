#!/usr/bin/env python3
"""
Reference answer for: Deadline I/O Scheduler
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void deadline_init(struct deadline_scheduler *sched, double read_deadline_ms, double write_deadline_ms) {
    sched->num_reads = 0;
    sched->num_writes = 0;
    sched->read_deadline_ms = read_deadline_ms;
    sched->write_deadline_ms = write_deadline_ms;
    sched->current_time = 0;
    sched->request_counter = 0;
    sched->total_requests = 0;
    sched->deadline_violations = 0;
    sched->total_read_latency = 0;
    sched->total_write_latency = 0;
    sched->reads_completed = 0;
    sched->writes_completed = 0;
}

void deadline_add_request(struct deadline_scheduler *sched, int track, int is_read) {
    sched->request_counter++;

    if (is_read) {
        if (sched->num_reads >= MAX_REQUESTS) return;
        sched->read_queue[sched->num_reads].track = track;
        sched->read_queue[sched->num_reads].is_read = 1;
        sched->read_queue[sched->num_reads].arrival_time = sched->current_time;
        sched->read_queue[sched->num_reads].req_id = sched->request_counter;
        sched->num_reads++;
    } else {
        if (sched->num_writes >= MAX_REQUESTS) return;
        sched->write_queue[sched->num_writes].track = track;
        sched->write_queue[sched->num_writes].is_read = 0;
        sched->write_queue[sched->num_writes].arrival_time = sched->current_time;
        sched->write_queue[sched->num_writes].req_id = sched->request_counter;
        sched->num_writes++;
    }
}

static void remove_from_queue(struct io_request *queue, int *count, int idx) {
    for (int i = idx; i < *count - 1; i++) {
        queue[i] = queue[i + 1];
    }
    (*count)--;
}

static int find_closest(struct io_request *queue, int count, int current_track) {
    if (count == 0) return -1;

    int best_idx = 0;
    int best_dist = abs(queue[0].track - current_track);

    for (int i = 1; i < count; i++) {
        int dist = abs(queue[i].track - current_track);
        if (dist < best_dist) {
            best_dist = dist;
            best_idx = i;
        }
    }
    return best_idx;
}

void deadline_get_next(struct deadline_scheduler *sched, double current_time,
                       int current_track, int *next_track, int *is_read) {
    sched->current_time = current_time;

    if (sched->num_reads == 0 && sched->num_writes == 0) {
        *next_track = -1;
        *is_read = -1;
        return;
    }

    /* Check for expired reads */
    int expired_read_idx = -1;
    double oldest_read_time = -1;
    for (int i = 0; i < sched->num_reads; i++) {
        double age = current_time - sched->read_queue[i].arrival_time;
        if (age >= sched->read_deadline_ms) {
            if (oldest_read_time < 0 || sched->read_queue[i].arrival_time < oldest_read_time) {
                oldest_read_time = sched->read_queue[i].arrival_time;
                expired_read_idx = i;
            }
        }
    }

    /* Check for expired writes */
    int expired_write_idx = -1;
    double oldest_write_time = -1;
    for (int i = 0; i < sched->num_writes; i++) {
        double age = current_time - sched->write_queue[i].arrival_time;
        if (age >= sched->write_deadline_ms) {
            if (oldest_write_time < 0 || sched->write_queue[i].arrival_time < oldest_write_time) {
                oldest_write_time = sched->write_queue[i].arrival_time;
                expired_write_idx = i;
            }
        }
    }

    /* Priority: expired reads > expired writes > pending reads > pending writes */
    struct io_request req;
    int from_read_queue = 0;

    if (expired_read_idx >= 0) {
        req = sched->read_queue[expired_read_idx];
        remove_from_queue(sched->read_queue, &sched->num_reads, expired_read_idx);
        from_read_queue = 1;
    } else if (expired_write_idx >= 0) {
        req = sched->write_queue[expired_write_idx];
        remove_from_queue(sched->write_queue, &sched->num_writes, expired_write_idx);
        from_read_queue = 0;
    } else if (sched->num_reads > 0) {
        int idx = find_closest(sched->read_queue, sched->num_reads, current_track);
        req = sched->read_queue[idx];
        remove_from_queue(sched->read_queue, &sched->num_reads, idx);
        from_read_queue = 1;
    } else {
        int idx = find_closest(sched->write_queue, sched->num_writes, current_track);
        req = sched->write_queue[idx];
        remove_from_queue(sched->write_queue, &sched->num_writes, idx);
        from_read_queue = 0;
    }

    double latency = current_time - req.arrival_time;

    if (from_read_queue) {
        sched->total_read_latency += latency;
        sched->reads_completed++;
        if (latency > sched->read_deadline_ms) {
            sched->deadline_violations++;
        }
    } else {
        sched->total_write_latency += latency;
        sched->writes_completed++;
        if (latency > sched->write_deadline_ms) {
            sched->deadline_violations++;
        }
    }

    sched->total_requests++;

    *next_track = req.track;
    *is_read = req.is_read;
}

void deadline_get_stats(struct deadline_scheduler *sched, struct deadline_stats *stats) {
    stats->total_requests = sched->total_requests;
    stats->deadline_violations = sched->deadline_violations;

    if (sched->reads_completed > 0) {
        stats->avg_read_latency = sched->total_read_latency / sched->reads_completed;
    } else {
        stats->avg_read_latency = 0.0;
    }

    if (sched->writes_completed > 0) {
        stats->avg_write_latency = sched->total_write_latency / sched->writes_completed;
    } else {
        stats->avg_write_latency = 0.0;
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

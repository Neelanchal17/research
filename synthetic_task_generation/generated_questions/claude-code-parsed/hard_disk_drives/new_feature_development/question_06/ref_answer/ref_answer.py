#!/usr/bin/env python3
"""
Reference answer for: Add I/O Request Tracing
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int find_request(DiskIOTracer *tracer, int request_id) {
    for (int i = 0; i < tracer->request_count; i++) {
        if (tracer->requests[i].request_id == request_id) {
            return i;
        }
    }
    return -1;
}

static void add_event(DiskIOTracer *tracer, int request_id, int event_type,
                      float timestamp, int sector, bool is_read, int size_bytes,
                      float service_time_ms) {
    if (tracer->event_count >= tracer->buffer_size) {
        /* Ring buffer: overwrite oldest event */
        for (int i = 0; i < tracer->event_count - 1; i++) {
            tracer->events[i] = tracer->events[i + 1];
        }
        tracer->event_count--;
        tracer->events_dropped++;
    }

    TraceEvent *event = &tracer->events[tracer->event_count++];
    event->event_id = tracer->next_event_id++;
    event->request_id = request_id;
    event->event_type = event_type;
    event->timestamp = timestamp;
    event->sector = sector;
    event->is_read = is_read;
    event->size_bytes = size_bytes;
    event->service_time_ms = service_time_ms;
}

void tracer_init(DiskIOTracer *tracer, int buffer_size) {
    tracer->buffer_size = (buffer_size < MAX_TRACE_EVENTS) ? buffer_size : MAX_TRACE_EVENTS;
    tracer->event_count = 0;
    tracer->next_event_id = 0;
    tracer->events_dropped = 0;
    tracer->request_count = 0;
}

void tracer_trace_submit(DiskIOTracer *tracer, int request_id, int sector,
                         float queue_time, bool is_read, int size_bytes) {
    /* Store request info */
    if (tracer->request_count < MAX_TRACE_EVENTS) {
        RequestInfo *req = &tracer->requests[tracer->request_count++];
        req->request_id = request_id;
        req->sector = sector;
        req->is_read = is_read;
        req->size_bytes = size_bytes;
        req->submit_time = queue_time;
        req->start_time = 0;
        req->service_time_ms = 0;
    }

    add_event(tracer, request_id, EVENT_SUBMIT, queue_time, sector, is_read, size_bytes, 0);
}

void tracer_trace_start(DiskIOTracer *tracer, int request_id, float start_time) {
    int idx = find_request(tracer, request_id);
    if (idx >= 0) {
        tracer->requests[idx].start_time = start_time;
    }

    /* Find request info for sector/read/size */
    int sector = 0;
    bool is_read = false;
    int size_bytes = 0;
    if (idx >= 0) {
        sector = tracer->requests[idx].sector;
        is_read = tracer->requests[idx].is_read;
        size_bytes = tracer->requests[idx].size_bytes;
    }

    add_event(tracer, request_id, EVENT_START, start_time, sector, is_read, size_bytes, 0);
}

void tracer_trace_complete(DiskIOTracer *tracer, int request_id, float complete_time) {
    int idx = find_request(tracer, request_id);
    float service_time = 0;
    int sector = 0;
    bool is_read = false;
    int size_bytes = 0;

    if (idx >= 0) {
        service_time = complete_time - tracer->requests[idx].start_time;
        tracer->requests[idx].service_time_ms = service_time;
        sector = tracer->requests[idx].sector;
        is_read = tracer->requests[idx].is_read;
        size_bytes = tracer->requests[idx].size_bytes;
    }

    add_event(tracer, request_id, EVENT_COMPLETE, complete_time, sector, is_read, size_bytes, service_time);
}

int tracer_get_trace(DiskIOTracer *tracer, int start_idx, int count, TraceEvent *results) {
    int result_count = 0;

    for (int i = start_idx; i < tracer->event_count && result_count < count; i++) {
        results[result_count++] = tracer->events[i];
    }

    return result_count;
}

int tracer_filter_trace(DiskIOTracer *tracer, bool filter_is_read, bool is_read_value,
                        TraceEvent *results, int max_results) {
    int result_count = 0;

    for (int i = 0; i < tracer->event_count && result_count < max_results; i++) {
        bool match = true;

        if (filter_is_read && tracer->events[i].is_read != is_read_value) {
            match = false;
        }

        if (match) {
            results[result_count++] = tracer->events[i];
        }
    }

    return result_count;
}

int tracer_export_trace_json(DiskIOTracer *tracer, char *buffer, int buffer_size) {
    int written = 0;
    written += snprintf(buffer + written, buffer_size - written, "[");

    for (int i = 0; i < tracer->event_count && written < buffer_size - 100; i++) {
        if (i > 0) {
            written += snprintf(buffer + written, buffer_size - written, ",");
        }
        written += snprintf(buffer + written, buffer_size - written,
            "{\\\"event_id\\\":%d,\\\"request_id\\\":%d,\\\"event_type\\\":%d,\\\"timestamp\\\":%.2f}",
            tracer->events[i].event_id,
            tracer->events[i].request_id,
            tracer->events[i].event_type,
            tracer->events[i].timestamp);
    }

    written += snprintf(buffer + written, buffer_size - written, "]");
    return written;
}

TraceStats tracer_get_stats(DiskIOTracer *tracer) {
    TraceStats stats = {0};

    stats.total_events = tracer->event_count;
    stats.events_dropped = tracer->events_dropped;

    if (tracer->event_count > 0) {
        stats.oldest_timestamp = tracer->events[0].timestamp;
        stats.newest_timestamp = tracer->events[tracer->event_count - 1].timestamp;
    }

    return stats;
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

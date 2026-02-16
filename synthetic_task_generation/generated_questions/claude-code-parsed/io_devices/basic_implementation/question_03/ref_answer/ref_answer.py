#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 5: Add I/O Tracing Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void tracer_init(struct io_tracer *t, int buffer_size) {
    t->events = (struct trace_event *)malloc(buffer_size * sizeof(struct trace_event));
    t->buffer_size = buffer_size;
    t->head = 0;
    t->count = 0;
    t->pending_count = 0;
    t->enabled = false;
    t->current_time = 0;
}

void tracer_destroy(struct io_tracer *t) {
    if (t->events) {
        free(t->events);
        t->events = NULL;
    }
}

void tracer_enable(struct io_tracer *t) {
    t->enabled = true;
}

void tracer_disable(struct io_tracer *t) {
    t->enabled = false;
}

static void add_event(struct io_tracer *t, struct trace_event *e) {
    if (!t->enabled) return;

    int idx = (t->head + t->count) % t->buffer_size;
    if (t->count >= t->buffer_size) {
        t->head = (t->head + 1) % t->buffer_size;
    } else {
        t->count++;
    }
    t->events[idx] = *e;
}

void tracer_trace_submit(struct io_tracer *t, int request_id, int op,
                         uint64_t offset, uint32_t size) {
    if (!t->enabled) return;

    struct trace_event e = {0};
    e.timestamp = t->current_time++;
    e.event_type = EVENT_SUBMIT;
    e.request_id = request_id;
    e.op = op;
    e.offset = offset;
    e.size = size;
    add_event(t, &e);

    if (t->pending_count < MAX_PENDING_IOS) {
        t->pending_ios[t->pending_count++] = request_id;
    }
}

void tracer_trace_complete(struct io_tracer *t, int request_id,
                           uint32_t latency_us, int status) {
    if (!t->enabled) return;

    struct trace_event e = {0};
    e.timestamp = t->current_time++;
    e.event_type = EVENT_COMPLETE;
    e.request_id = request_id;
    e.latency_us = latency_us;
    e.status = status;
    add_event(t, &e);

    /* Remove from pending */
    for (int i = 0; i < t->pending_count; i++) {
        if (t->pending_ios[i] == request_id) {
            for (int j = i; j < t->pending_count - 1; j++) {
                t->pending_ios[j] = t->pending_ios[j + 1];
            }
            t->pending_count--;
            break;
        }
    }
}

void tracer_trace_interrupt(struct io_tracer *t, int irq,
                            uint32_t handler_time_ns) {
    if (!t->enabled) return;

    struct trace_event e = {0};
    e.timestamp = t->current_time++;
    e.event_type = EVENT_INTERRUPT;
    e.irq = irq;
    e.handler_time_ns = handler_time_ns;
    add_event(t, &e);
}

int tracer_get_trace(struct io_tracer *t, struct trace_event *out_events,
                     int max_events) {
    int count = t->count < max_events ? t->count : max_events;
    for (int i = 0; i < count; i++) {
        int idx = (t->head + i) % t->buffer_size;
        out_events[i] = t->events[idx];
    }
    return count;
}

int tracer_get_pending_ios(struct io_tracer *t, int *out_ids, int max_ids) {
    int count = t->pending_count < max_ids ? t->pending_count : max_ids;
    for (int i = 0; i < count; i++) {
        out_ids[i] = t->pending_ios[i];
    }
    return count;
}

int tracer_export_json(struct io_tracer *t, char *buf, int buf_size) {
    int offset = 0;
    offset += snprintf(buf + offset, buf_size - offset, "[");

    for (int i = 0; i < t->count && offset < buf_size - 100; i++) {
        int idx = (t->head + i) % t->buffer_size;
        struct trace_event *e = &t->events[idx];

        if (i > 0) offset += snprintf(buf + offset, buf_size - offset, ",");

        const char *type_str = e->event_type == EVENT_SUBMIT ? "SUBMIT" :
                               e->event_type == EVENT_COMPLETE ? "COMPLETE" : "INTERRUPT";
        const char *op_str = e->op == OP_READ ? "READ" : "WRITE";

        offset += snprintf(buf + offset, buf_size - offset,
            "{\\\"type\\\":\\\"%s\\\",\\\"op\\\":\\\"%s\\\",\\\"rid\\\":%d}",
            type_str, op_str, e->request_id);
    }

    offset += snprintf(buf + offset, buf_size - offset, "]");
    return offset;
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

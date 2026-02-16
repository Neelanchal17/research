#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 11: File Change Notification

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void notify_init(struct notify_system *ns) {
    ns->watch_count = 0;
    ns->event_head = 0;
    ns->event_tail = 0;
    for (int i = 0; i < MAX_WATCHES; i++) {
        ns->watches[i].valid = false;
    }
    for (int i = 0; i < MAX_EVENTS; i++) {
        ns->events[i].valid = false;
    }
}

int notify_add_watch(struct notify_system *ns, int inode, uint32_t mask) {
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (!ns->watches[i].valid) {
            ns->watches[i].inode = inode;
            ns->watches[i].mask = mask;
            ns->watches[i].valid = true;
            ns->watch_count++;
            return i;  /* Return watch ID */
        }
    }
    return -1;
}

int notify_remove_watch(struct notify_system *ns, int watch_id) {
    if (watch_id < 0 || watch_id >= MAX_WATCHES) return -1;
    if (!ns->watches[watch_id].valid) return -1;
    ns->watches[watch_id].valid = false;
    ns->watch_count--;
    return 0;
}

void notify_emit(struct notify_system *ns, int inode, uint32_t event_type) {
    /* Find matching watch */
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (ns->watches[i].valid &&
            ns->watches[i].inode == inode &&
            (ns->watches[i].mask & event_type)) {
            /* Add event to queue */
            int idx = ns->event_tail;
            ns->events[idx].watch_id = i;
            ns->events[idx].inode = inode;
            ns->events[idx].event_type = event_type;
            ns->events[idx].valid = true;
            ns->event_tail = (ns->event_tail + 1) % MAX_EVENTS;
        }
    }
}

int notify_poll(struct notify_system *ns, struct fs_event *event) {
    if (ns->event_head == ns->event_tail &&
        !ns->events[ns->event_head].valid) {
        return -1;  /* No events */
    }

    *event = ns->events[ns->event_head];
    ns->events[ns->event_head].valid = false;
    ns->event_head = (ns->event_head + 1) % MAX_EVENTS;
    return 0;
}

int notify_pending(struct notify_system *ns) {
    int count = 0;
    for (int i = 0; i < MAX_EVENTS; i++) {
        if (ns->events[i].valid) count++;
    }
    return count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

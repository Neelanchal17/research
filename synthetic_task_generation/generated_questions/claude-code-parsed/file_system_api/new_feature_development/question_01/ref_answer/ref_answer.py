#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 1: File Change Notification System

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
```c
#include <string.h>

static int next_wd = 1;

/* Initialize watch system */
void watch_init(watch_system_t *ws) {
    memset(ws, 0, sizeof(watch_system_t));
    ws->event_head = 0;
    ws->event_tail = 0;
    ws->watch_count = 0;
    next_wd = 1;
}

/* Add watch on path for specified events. Returns watch descriptor or -1 */
int watch_add(watch_system_t *ws, const char *path, uint32_t mask) {
    if (ws->watch_count >= MAX_WATCHES) {
        return -1;
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (!ws->watches[i].in_use) {
            ws->watches[i].wd = next_wd++;
            strncpy(ws->watches[i].path, path, MAX_PATH - 1);
            ws->watches[i].path[MAX_PATH - 1] = '\\0';
            ws->watches[i].mask = mask;
            ws->watches[i].in_use = true;
            ws->watch_count++;
            return ws->watches[i].wd;
        }
    }
    return -1;
}

/* Remove watch by descriptor. Returns 0 on success, -1 on error */
int watch_remove(watch_system_t *ws, int wd) {
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (ws->watches[i].in_use && ws->watches[i].wd == wd) {
            ws->watches[i].in_use = false;
            ws->watch_count--;
            return 0;
        }
    }
    return -1;
}

/* Check if path matches watch (path is under watched directory) */
static bool path_matches(const char *watch_path, const char *event_path) {
    size_t watch_len = strlen(watch_path);
    if (strncmp(watch_path, event_path, watch_len) == 0) {
        /* Exact match or event is under watch directory */
        if (event_path[watch_len] == '\\0' || event_path[watch_len] == '/') {
            return true;
        }
    }
    return false;
}

/* Simulate file event (for testing) */
void watch_trigger_event(watch_system_t *ws, const char *path, uint32_t event_type) {
    /* Check all watches */
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (ws->watches[i].in_use &&
            path_matches(ws->watches[i].path, path) &&
            (ws->watches[i].mask & event_type)) {
            /* Add event to queue */
            int next_tail = (ws->event_tail + 1) % 256;
            if (next_tail != ws->event_head) {  /* Queue not full */
                ws->events[ws->event_tail].wd = ws->watches[i].wd;
                ws->events[ws->event_tail].event_type = event_type;
                strncpy(ws->events[ws->event_tail].name, path, MAX_PATH - 1);
                ws->events[ws->event_tail].name[MAX_PATH - 1] = '\\0';
                ws->event_tail = next_tail;
            }
            break;  /* Only one event per trigger */
        }
    }
}

/* Get next event. Returns true if event available, false if queue empty */
bool watch_get_event(watch_system_t *ws, file_event_t *event) {
    if (ws->event_head == ws->event_tail) {
        return false;  /* Queue empty */
    }
    *event = ws->events[ws->event_head];
    ws->event_head = (ws->event_head + 1) % 256;
    return true;
}

/* Get number of pending events */
int watch_pending_count(watch_system_t *ws) {
    int count = ws->event_tail - ws->event_head;
    if (count < 0) {
        count += 256;
    }
    return count;
}
```
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

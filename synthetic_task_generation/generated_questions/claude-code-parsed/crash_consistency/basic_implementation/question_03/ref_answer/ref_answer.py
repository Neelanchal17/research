#!/usr/bin/env python3
"""
Reference answer for: Circular Log Buffer Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void circular_log_init(CircularLog *log, int capacity) {
    log->capacity = capacity;
    log->entries = (LogEntry*)calloc(capacity, sizeof(LogEntry));
    log->head = 0;
    log->tail = 0;
    log->count = 0;
}

void circular_log_destroy(CircularLog *log) {
    free(log->entries);
    log->entries = NULL;
}

int circular_log_append(CircularLog *log, const uint8_t *entry, size_t len) {
    if (log->count >= log->capacity) return -1;
    int pos = log->tail;
    LogEntry *e = &log->entries[pos];
    memcpy(e->data, entry, len < MAX_ENTRY_SIZE ? len : MAX_ENTRY_SIZE);
    e->data_len = len;
    e->checkpointed = false;
    log->tail = (log->tail + 1) % log->capacity;
    log->count++;
    return pos;
}

bool circular_log_read(CircularLog *log, int position, uint8_t *out_data, size_t *out_len) {
    if (position < 0 || position >= log->capacity) return false;
    LogEntry *e = &log->entries[position];
    memcpy(out_data, e->data, e->data_len);
    *out_len = e->data_len;
    return true;
}

bool circular_log_checkpoint(CircularLog *log, int position) {
    if (log->count == 0) return false;
    // Checkpoint from head up to and including position
    int entries_to_checkpoint = 0;
    int i = log->head;
    // Count how many entries to checkpoint
    while (entries_to_checkpoint < log->count) {
        log->entries[i].checkpointed = true;
        entries_to_checkpoint++;
        if (i == position) break;
        i = (i + 1) % log->capacity;
    }
    // Move head past checkpointed entries
    log->head = (position + 1) % log->capacity;
    log->count -= entries_to_checkpoint;
    return true;
}

int circular_log_get_active_count(CircularLog *log) {
    return log->count;
}

bool circular_log_is_full(CircularLog *log) {
    return log->count >= log->capacity;
}

int circular_log_space_available(CircularLog *log) {
    return log->capacity - log->count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 19: Device Timeout Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static struct operation *find_operation(struct timeout_manager *tm, int op_id) {
    for (int i = 0; i < MAX_OPERATIONS; i++) {
        if (tm->operations[i].active && tm->operations[i].op_id == op_id) {
            return &tm->operations[i];
        }
    }
    return NULL;
}

void timeout_init(struct timeout_manager *tm) {
    tm->active_count = 0;
    for (int i = 0; i < MAX_OPERATIONS; i++) {
        tm->operations[i].active = false;
    }
}

bool timeout_start_operation(struct timeout_manager *tm, int op_id, uint64_t timeout_ms) {
    /* Check if op_id already exists */
    if (find_operation(tm, op_id) != NULL) {
        return false;
    }
    /* Find empty slot */
    for (int i = 0; i < MAX_OPERATIONS; i++) {
        if (!tm->operations[i].active) {
            tm->operations[i].op_id = op_id;
            tm->operations[i].deadline_ms = timeout_ms;
            tm->operations[i].active = true;
            tm->active_count++;
            return true;
        }
    }
    return false;
}

bool timeout_check(struct timeout_manager *tm, int op_id, uint64_t current_time_ms) {
    struct operation *op = find_operation(tm, op_id);
    if (op == NULL) {
        return false;
    }
    return current_time_ms >= op->deadline_ms;
}

bool timeout_complete_operation(struct timeout_manager *tm, int op_id) {
    struct operation *op = find_operation(tm, op_id);
    if (op == NULL) {
        return false;
    }
    op->active = false;
    tm->active_count--;
    return true;
}

int timeout_get_expired(struct timeout_manager *tm, uint64_t current_time_ms, int *out_ids, int max_ids) {
    int count = 0;
    for (int i = 0; i < MAX_OPERATIONS && count < max_ids; i++) {
        if (tm->operations[i].active && current_time_ms >= tm->operations[i].deadline_ms) {
            out_ids[count++] = tm->operations[i].op_id;
        }
    }
    return count;
}

int timeout_get_active_count(struct timeout_manager *tm) {
    return tm->active_count;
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

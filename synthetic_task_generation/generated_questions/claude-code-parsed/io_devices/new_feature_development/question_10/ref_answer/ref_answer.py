#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 10: Add Asynchronous I/O Completion API
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int find_request(struct async_io_manager *mgr, int request_id) {
    for (int i = 0; i < MAX_PENDING; i++) {
        if (mgr->requests[i].active && mgr->requests[i].request_id == request_id) {
            return i;
        }
    }
    return -1;
}

void async_init(struct async_io_manager *mgr) {
    mgr->next_request_id = 0;
    mgr->pending_count = 0;
    mgr->current_time = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        mgr->requests[i].active = false;
    }
}

int async_submit(struct async_io_manager *mgr, int op, uint64_t offset,
                 uint32_t size, io_callback_t callback) {
    if (mgr->pending_count >= MAX_PENDING) return -1;

    /* Find free slot */
    int idx = -1;
    for (int i = 0; i < MAX_PENDING; i++) {
        if (!mgr->requests[i].active) {
            idx = i;
            break;
        }
    }
    if (idx < 0) return -1;

    int rid = mgr->next_request_id++;
    mgr->requests[idx].request_id = rid;
    mgr->requests[idx].op = op;
    mgr->requests[idx].offset = offset;
    mgr->requests[idx].size = size;
    mgr->requests[idx].status = STATUS_PENDING;
    mgr->requests[idx].data = NULL;
    mgr->requests[idx].callback = callback;
    mgr->requests[idx].active = true;
    mgr->requests[idx].submit_time = mgr->current_time;
    mgr->pending_count++;

    return rid;
}

int async_poll(struct async_io_manager *mgr, struct completion *completions,
               int max_completions, uint32_t timeout_ms) {
    int count = 0;

    for (int i = 0; i < MAX_PENDING && count < max_completions; i++) {
        if (mgr->requests[i].active && mgr->requests[i].status != STATUS_PENDING) {
            completions[count].request_id = mgr->requests[i].request_id;
            completions[count].status = mgr->requests[i].status;
            completions[count].data = mgr->requests[i].data;
            completions[count].size = mgr->requests[i].size;

            /* Invoke callback if set */
            if (mgr->requests[i].callback) {
                mgr->requests[i].callback(mgr->requests[i].request_id,
                                          mgr->requests[i].status,
                                          mgr->requests[i].data,
                                          mgr->requests[i].size);
            }

            mgr->requests[i].active = false;
            mgr->pending_count--;
            count++;
        }
    }

    return count;
}

bool async_wait(struct async_io_manager *mgr, int request_id,
                uint32_t timeout_ms, int *out_status, void **out_data) {
    int idx = find_request(mgr, request_id);
    if (idx < 0) return false;

    if (mgr->requests[idx].status != STATUS_PENDING) {
        *out_status = mgr->requests[idx].status;
        *out_data = mgr->requests[idx].data;
        return true;
    }

    return false;
}

bool async_cancel(struct async_io_manager *mgr, int request_id) {
    int idx = find_request(mgr, request_id);
    if (idx < 0) return false;

    if (mgr->requests[idx].status == STATUS_PENDING) {
        mgr->requests[idx].status = STATUS_CANCELLED;
        mgr->requests[idx].active = false;
        mgr->pending_count--;
        return true;
    }

    return false;
}

int async_get_pending_count(struct async_io_manager *mgr) {
    return mgr->pending_count;
}

void async_complete_request(struct async_io_manager *mgr, int request_id,
                            int status, void *data, int size) {
    int idx = find_request(mgr, request_id);
    if (idx >= 0) {
        mgr->requests[idx].status = status;
        mgr->requests[idx].data = data;
        mgr->requests[idx].complete_time = mgr->current_time;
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

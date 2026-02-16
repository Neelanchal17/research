#!/usr/bin/env python3
"""
Reference answer for: Crash Injection Testing Framework
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void ci_init(CrashInjector *ci) {
    memset(ci, 0, sizeof(CrashInjector));
    ci->active_crash_point = -1;
}

int ci_add_crash_point(CrashInjector *ci, const char *name, int after_writes) {
    if (ci->crash_point_count >= MAX_CRASH_POINTS) return -1;
    int idx = ci->crash_point_count++;
    strncpy(ci->crash_points[idx].name, name, 63);
    ci->crash_points[idx].crash_after_write = after_writes;
    ci->crash_points[idx].triggered = false;
    return idx;
}

void ci_set_active_crash(CrashInjector *ci, int crash_point_id) {
    ci->active_crash_point = crash_point_id;
}

bool ci_write(CrashInjector *ci, int block_id, const uint8_t *data) {
    if (ci->crashed || ci->write_count >= MAX_WRITES) return false;
    WriteOp *w = &ci->writes[ci->write_count++];
    w->write_id = ci->write_count - 1;
    w->block_id = block_id;
    memcpy(w->data, data, 256);
    w->completed = true;
    return true;
}

bool ci_check_crash(CrashInjector *ci) {
    if (ci->active_crash_point < 0) return false;
    CrashPoint *cp = &ci->crash_points[ci->active_crash_point];
    if (ci->write_count >= cp->crash_after_write && !cp->triggered) {
        cp->triggered = true;
        ci->crashed = true;
        ci->writes_before_crash = ci->write_count;
        return true;
    }
    return false;
}

void ci_reset(CrashInjector *ci) {
    ci->write_count = 0;
    ci->crashed = false;
    ci->writes_before_crash = 0;
    for (int i = 0; i < ci->crash_point_count; i++)
        ci->crash_points[i].triggered = false;
}

int ci_get_completed_writes(CrashInjector *ci, int *block_ids, int max) {
    int count = 0;
    for (int i = 0; i < ci->write_count && count < max; i++) {
        if (ci->writes[i].completed)
            block_ids[count++] = ci->writes[i].block_id;
    }
    return count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

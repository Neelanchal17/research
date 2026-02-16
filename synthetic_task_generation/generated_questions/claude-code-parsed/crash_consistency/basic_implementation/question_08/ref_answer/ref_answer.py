#!/usr/bin/env python3
"""
Reference answer for: Soft Updates Dependency Tracker
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void soft_updates_init(SoftUpdatesTracker *t) {
    memset(t, 0, sizeof(*t));
}

void soft_updates_add_dependency(SoftUpdatesTracker *t, int block_a, int block_b) {
    if (block_b < MAX_BLOCKS && t->dep_count[block_b] < MAX_DEPS) {
        t->deps[block_b][t->dep_count[block_b]++] = block_a;
    }
}

bool soft_updates_can_write(SoftUpdatesTracker *t, int block_id) {
    if (block_id >= MAX_BLOCKS) return false;
    for (int i = 0; i < t->dep_count[block_id]; i++) {
        if (!t->written[t->deps[block_id][i]]) return false;
    }
    return true;
}

void soft_updates_mark_written(SoftUpdatesTracker *t, int block_id) {
    if (block_id < MAX_BLOCKS) t->written[block_id] = true;
}

static bool dfs_cycle(SoftUpdatesTracker *t, int node, bool *visited, bool *stack) {
    if (stack[node]) return true;
    if (visited[node]) return false;
    visited[node] = true;
    stack[node] = true;
    for (int i = 0; i < t->dep_count[node]; i++) {
        if (dfs_cycle(t, t->deps[node][i], visited, stack)) return true;
    }
    stack[node] = false;
    return false;
}

bool soft_updates_has_cycle(SoftUpdatesTracker *t) {
    bool visited[MAX_BLOCKS] = {0}, stack[MAX_BLOCKS] = {0};
    for (int i = 0; i < MAX_BLOCKS; i++) {
        if (dfs_cycle(t, i, visited, stack)) return true;
    }
    return false;
}

int soft_updates_get_write_order(SoftUpdatesTracker *t, int *out_order, int max) {
    if (soft_updates_has_cycle(t)) return 0;
    bool visited[MAX_BLOCKS] = {0};
    int count = 0;
    bool changed = true;
    while (changed && count < max) {
        changed = false;
        for (int i = 0; i < MAX_BLOCKS; i++) {
            if (!visited[i] && t->dep_count[i] > 0) {
                bool ready = true;
                for (int j = 0; j < t->dep_count[i]; j++) {
                    if (!visited[t->deps[i][j]]) { ready = false; break; }
                }
                if (ready) { visited[i] = true; out_order[count++] = i; changed = true; }
            }
        }
        for (int i = 0; i < MAX_BLOCKS && count < max; i++) {
            if (!visited[i] && t->dep_count[i] == 0) {
                bool has_dep = false;
                for (int j = 0; j < MAX_BLOCKS; j++) {
                    for (int k = 0; k < t->dep_count[j]; k++) {
                        if (t->deps[j][k] == i) { has_dep = true; break; }
                    }
                    if (has_dep) break;
                }
                if (has_dep) { visited[i] = true; out_order[count++] = i; changed = true; }
            }
        }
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

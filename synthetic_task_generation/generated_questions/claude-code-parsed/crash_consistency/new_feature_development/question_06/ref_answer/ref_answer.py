#!/usr/bin/env python3
"""
Reference answer for: Soft Updates Dependency Tracker
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int find_node(SoftUpdates *su, int block_id) {
    for (int i = 0; i < su->node_count; i++)
        if (su->nodes[i].block_id == block_id) return i;
    return -1;
}

void su_init(SoftUpdates *su) {
    memset(su, 0, sizeof(SoftUpdates));
}

int su_add_block(SoftUpdates *su, int block_id) {
    if (su->node_count >= MAX_BLOCKS) return -1;
    int idx = su->node_count++;
    su->nodes[idx].block_id = block_id;
    su->nodes[idx].dep_count = 0;
    su->nodes[idx].written = false;
    su->nodes[idx].safe_to_write = true;
    return idx;
}

bool su_add_dependency(SoftUpdates *su, int block_id, int depends_on) {
    int idx = find_node(su, block_id);
    if (idx < 0) return false;
    if (su->nodes[idx].dep_count >= 8) return false;
    su->nodes[idx].depends_on[su->nodes[idx].dep_count++] = depends_on;
    su->nodes[idx].safe_to_write = false;
    return true;
}

static bool dfs_cycle(SoftUpdates *su, int node, bool *visited, bool *rec_stack) {
    visited[node] = true;
    rec_stack[node] = true;
    for (int i = 0; i < su->nodes[node].dep_count; i++) {
        int dep_idx = find_node(su, su->nodes[node].depends_on[i]);
        if (dep_idx >= 0) {
            if (!visited[dep_idx] && dfs_cycle(su, dep_idx, visited, rec_stack)) return true;
            else if (rec_stack[dep_idx]) return true;
        }
    }
    rec_stack[node] = false;
    return false;
}

bool su_check_cycle(SoftUpdates *su) {
    bool visited[MAX_BLOCKS] = {false};
    bool rec_stack[MAX_BLOCKS] = {false};
    for (int i = 0; i < su->node_count; i++) {
        if (!visited[i] && dfs_cycle(su, i, visited, rec_stack)) {
            su->has_cycle = true;
            return true;
        }
    }
    return false;
}

int su_get_ready_blocks(SoftUpdates *su, int *out_blocks, int max) {
    int count = 0;
    for (int i = 0; i < su->node_count && count < max; i++) {
        if (su->nodes[i].written) continue;
        bool ready = true;
        for (int j = 0; j < su->nodes[i].dep_count; j++) {
            int dep_idx = find_node(su, su->nodes[i].depends_on[j]);
            if (dep_idx >= 0 && !su->nodes[dep_idx].written) {
                ready = false;
                break;
            }
        }
        if (ready) out_blocks[count++] = su->nodes[i].block_id;
    }
    return count;
}

bool su_mark_written(SoftUpdates *su, int block_id) {
    int idx = find_node(su, block_id);
    if (idx < 0) return false;
    su->nodes[idx].written = true;
    su->writes_ordered++;
    return true;
}

void su_get_stats(SoftUpdates *su, int *ordered, int *reordered) {
    *ordered = su->writes_ordered;
    *reordered = su->writes_reordered;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

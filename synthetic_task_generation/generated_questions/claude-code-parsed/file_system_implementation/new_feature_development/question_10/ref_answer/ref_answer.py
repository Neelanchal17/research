#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 10: File Versioning

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void version_init(struct versioned_file *vf) {
    vf->version_count = 0;
    vf->current_version = -1;
    for (int i = 0; i < MAX_VERSIONS; i++) {
        vf->versions[i].valid = false;
    }
}

int version_save(struct versioned_file *vf, const void *data, uint32_t size, uint32_t timestamp) {
    if (vf->version_count >= MAX_VERSIONS) {
        /* Shift versions, remove oldest */
        for (int i = 0; i < MAX_VERSIONS - 1; i++) {
            vf->versions[i] = vf->versions[i + 1];
        }
        vf->version_count = MAX_VERSIONS - 1;
    }

    int idx = vf->version_count;
    if (size > DATA_SIZE) size = DATA_SIZE;
    memcpy(vf->versions[idx].data, data, size);
    vf->versions[idx].size = size;
    vf->versions[idx].timestamp = timestamp;
    vf->versions[idx].valid = true;
    vf->version_count++;
    vf->current_version = idx;
    return idx;
}

int version_restore(struct versioned_file *vf, int version, void *data, uint32_t max_size) {
    if (version < 0 || version >= vf->version_count) return -1;
    if (!vf->versions[version].valid) return -1;

    uint32_t size = vf->versions[version].size;
    if (size > max_size) size = max_size;
    memcpy(data, vf->versions[version].data, size);
    return vf->versions[version].size;
}

int version_count(struct versioned_file *vf) {
    return vf->version_count;
}

int version_get_current(struct versioned_file *vf) {
    return vf->current_version;
}

int version_delete(struct versioned_file *vf, int version) {
    if (version < 0 || version >= vf->version_count) return -1;
    vf->versions[version].valid = false;
    return 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

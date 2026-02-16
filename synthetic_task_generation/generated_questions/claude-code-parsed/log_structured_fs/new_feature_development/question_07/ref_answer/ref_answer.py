#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 7: File Versioning
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static VersionedFile* find_file(VersionTracker *vt, const char *filename) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (vt->files[i].valid && strcmp(vt->files[i].name, filename) == 0) {
            return &vt->files[i];
        }
    }
    return NULL;
}

void ver_init(VersionTracker *vt) {
    vt->current_time = 0;
    for (int i = 0; i < MAX_FILES; i++) {
        vt->files[i].valid = false;
        vt->files[i].version_count = 0;
        vt->files[i].name[0] = 0;
    }
}

bool ver_record_write(VersionTracker *vt, const char *filename, int32_t segment) {
    VersionedFile *file = find_file(vt, filename);

    if (file == NULL) {
        /* Find empty slot */
        for (int i = 0; i < MAX_FILES; i++) {
            if (!vt->files[i].valid) {
                file = &vt->files[i];
                strncpy(file->name, filename, MAX_NAME_LEN);
                file->name[MAX_NAME_LEN] = 0;
                file->valid = true;
                file->version_count = 0;
                break;
            }
        }
    }

    if (file == NULL) {
        return false;  /* No space */
    }

    /* Shift versions down if at limit */
    if (file->version_count >= MAX_VERSIONS) {
        for (int i = MAX_VERSIONS - 1; i > 0; i--) {
            file->versions[i] = file->versions[i - 1];
        }
    } else {
        /* Shift existing versions */
        for (int i = file->version_count; i > 0; i--) {
            file->versions[i] = file->versions[i - 1];
        }
        file->version_count++;
    }

    /* Add new version at position 0 (current) */
    file->versions[0].segment = segment;
    file->versions[0].timestamp = vt->current_time;

    return true;
}

int ver_get_count(VersionTracker *vt, const char *filename) {
    VersionedFile *file = find_file(vt, filename);
    if (file == NULL) {
        return 0;
    }
    return file->version_count;
}

int32_t ver_get_version(VersionTracker *vt, const char *filename, int version_back) {
    VersionedFile *file = find_file(vt, filename);
    if (file == NULL) {
        return -1;
    }

    if (version_back < 0 || version_back >= file->version_count) {
        return -1;
    }

    return file->versions[version_back].segment;
}

void ver_tick(VersionTracker *vt) {
    vt->current_time++;
}

int ver_get_history(VersionTracker *vt, const char *filename, uint32_t *timestamps, int max) {
    VersionedFile *file = find_file(vt, filename);
    if (file == NULL) {
        return 0;
    }

    int count = file->version_count;
    if (count > max) {
        count = max;
    }

    for (int i = 0; i < count; i++) {
        timestamps[i] = file->versions[i].timestamp;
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

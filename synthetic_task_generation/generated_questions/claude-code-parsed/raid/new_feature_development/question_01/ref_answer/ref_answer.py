#!/usr/bin/env python3
"""
Reference answer for: RAID-1 Mirrored Write Operations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid1_init(RAID1Mirror *raid, int num_mirrors, int disk_size) {
    raid->num_mirrors = num_mirrors;
    raid->disk_size = disk_size;
    memset(raid->disk_failed, 0, sizeof(raid->disk_failed));
    memset(raid->block_written, 0, sizeof(raid->block_written));
}

WriteResult raid1_write(RAID1Mirror *raid, int block_num, uint8_t *data, size_t len) {
    WriteResult result = {false, {0}, 0};
    
    if (block_num < 0 || block_num >= raid->disk_size || len > 64) {
        return result;
    }
    
    for (int i = 0; i < raid->num_mirrors; i++) {
        if (!raid->disk_failed[i]) {
            memcpy(raid->disks[i][block_num], data, len);
            raid->block_written[i][block_num] = true;
            result.mirrors_written[result.num_mirrors_written++] = i;
        }
    }
    
    result.success = result.num_mirrors_written > 0;
    return result;
}

uint8_t* raid1_read(RAID1Mirror *raid, int block_num, int preferred_mirror) {
    if (block_num < 0 || block_num >= raid->disk_size) {
        return NULL;
    }
    
    /* Try preferred mirror first */
    if (preferred_mirror >= 0 && preferred_mirror < raid->num_mirrors &&
        !raid->disk_failed[preferred_mirror] &&
        raid->block_written[preferred_mirror][block_num]) {
        return raid->disks[preferred_mirror][block_num];
    }
    
    /* Try other mirrors */
    for (int i = 0; i < raid->num_mirrors; i++) {
        if (!raid->disk_failed[i] && raid->block_written[i][block_num]) {
            return raid->disks[i][block_num];
        }
    }
    
    return NULL;
}

void raid1_mark_disk_failed(RAID1Mirror *raid, int disk_num) {
    if (disk_num >= 0 && disk_num < raid->num_mirrors) {
        raid->disk_failed[disk_num] = true;
    }
}

RAID1Status raid1_get_status(RAID1Mirror *raid) {
    RAID1Status status = {raid->num_mirrors, {0}, 0, {0}, 0};
    
    for (int i = 0; i < raid->num_mirrors; i++) {
        if (raid->disk_failed[i]) {
            status.failed_disks[status.num_failed++] = i;
        } else {
            status.healthy_disks[status.num_healthy++] = i;
        }
    }
    
    return status;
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

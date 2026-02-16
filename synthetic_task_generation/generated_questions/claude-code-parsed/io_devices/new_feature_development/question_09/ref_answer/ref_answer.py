#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 9: Add Device Virtualization Layer
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int find_vdev(struct vdev_layer *vdl, const char *vdev_id) {
    for (int i = 0; i < vdl->vdev_count; i++) {
        if (vdl->vdevs[i].active && strcmp(vdl->vdevs[i].vdev_id, vdev_id) == 0) {
            return i;
        }
    }
    return -1;
}

void vdl_init(struct vdev_layer *vdl, struct physical_device *pdev) {
    vdl->pdev = pdev;
    vdl->vdev_count = 0;
    for (int i = 0; i < MAX_VDEVS; i++) {
        vdl->vdevs[i].active = false;
    }
}

bool vdl_create_vdev(struct vdev_layer *vdl, const char *vdev_id,
                     struct vdev_config *config) {
    if (vdl->vdev_count >= MAX_VDEVS) return false;

    int idx = vdl->vdev_count++;
    strncpy(vdl->vdevs[idx].vdev_id, vdev_id, MAX_ID_LEN - 1);
    vdl->vdevs[idx].vdev_id[MAX_ID_LEN - 1] = '\\0';
    vdl->vdevs[idx].config = *config;
    vdl->vdevs[idx].active = true;

    return true;
}

bool vdl_destroy_vdev(struct vdev_layer *vdl, const char *vdev_id) {
    int idx = find_vdev(vdl, vdev_id);
    if (idx < 0) return false;

    /* Shift remaining vdevs */
    for (int i = idx; i < vdl->vdev_count - 1; i++) {
        vdl->vdevs[i] = vdl->vdevs[i + 1];
    }
    vdl->vdev_count--;
    return true;
}

int vdl_read(struct vdev_layer *vdl, const char *vdev_id,
             uint8_t *buf, uint64_t offset, uint32_t size) {
    int idx = find_vdev(vdl, vdev_id);
    if (idx < 0) return -1;

    struct virtual_device *vdev = &vdl->vdevs[idx];

    /* Check bounds */
    if (offset + size > vdev->config.capacity) return -1;

    /* Calculate physical offset */
    uint64_t phys_offset = vdev->config.offset + offset;
    if (phys_offset + size > vdl->pdev->capacity) return -1;

    /* Perform read */
    memcpy(buf, vdl->pdev->data + phys_offset, size);
    return size;
}

int vdl_write(struct vdev_layer *vdl, const char *vdev_id,
              const uint8_t *buf, uint64_t offset, uint32_t size) {
    int idx = find_vdev(vdl, vdev_id);
    if (idx < 0) return -1;

    struct virtual_device *vdev = &vdl->vdevs[idx];

    /* Check readonly */
    if (vdev->config.readonly) return -1;

    /* Check bounds */
    if (offset + size > vdev->config.capacity) return -1;

    /* Calculate physical offset */
    uint64_t phys_offset = vdev->config.offset + offset;
    if (phys_offset + size > vdl->pdev->capacity) return -1;

    /* Perform write */
    memcpy(vdl->pdev->data + phys_offset, buf, size);
    return size;
}

int vdl_get_vdevs(struct vdev_layer *vdl, char out_ids[][MAX_ID_LEN],
                  int max_ids) {
    int count = 0;
    for (int i = 0; i < vdl->vdev_count && count < max_ids; i++) {
        if (vdl->vdevs[i].active) {
            strncpy(out_ids[count], vdl->vdevs[i].vdev_id, MAX_ID_LEN - 1);
            out_ids[count][MAX_ID_LEN - 1] = '\\0';
            count++;
        }
    }
    return count;
}

bool vdl_get_config(struct vdev_layer *vdl, const char *vdev_id,
                    struct vdev_config *out_config) {
    int idx = find_vdev(vdl, vdev_id);
    if (idx < 0) return false;

    *out_config = vdl->vdevs[idx].config;
    return true;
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

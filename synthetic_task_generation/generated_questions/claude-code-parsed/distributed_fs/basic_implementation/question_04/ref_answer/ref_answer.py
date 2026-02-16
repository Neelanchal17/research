#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
static file_t* find_file(nfs_server_t *s, nfs_fh_t *fh) {
    if (fh->volume_id != s->volume_id) return NULL;
    for (int i = 0; i < MAX_FILES; i++) {
        if (s->files[i].in_use && s->files[i].inode == fh->inode_num) {
            return &s->files[i];
        }
    }
    return NULL;
}

void nfs_server_init(nfs_server_t *s, uint32_t vid) {
    s->volume_id = vid;
    s->next_inode = 1;
    s->file_count = 0;
    memset(s->files, 0, sizeof(s->files));
}

int nfs_create(nfs_server_t *s, const char *name, nfs_fh_t *fh_out) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (!s->files[i].in_use) {
            s->files[i].inode = s->next_inode++;
            strncpy(s->files[i].name, name, 63);
            s->files[i].name[63] = '\0';
            s->files[i].size = 0;
            s->files[i].in_use = true;
            s->file_count++;
            fh_out->volume_id = s->volume_id;
            fh_out->inode_num = s->files[i].inode;
            fh_out->generation = 1;
            return 0;
        }
    }
    return -1;
}

int nfs_read(nfs_server_t *s, nfs_fh_t *fh, uint32_t off, uint32_t cnt, uint8_t *buf) {
    file_t *f = find_file(s, fh);
    if (!f) return -1;
    if (off >= f->size) return 0;
    uint32_t avail = f->size - off;
    uint32_t to_read = (cnt < avail) ? cnt : avail;
    memcpy(buf, f->data + off, to_read);
    return to_read;
}

int nfs_write(nfs_server_t *s, nfs_fh_t *fh, uint32_t off, uint32_t cnt, const uint8_t *data) {
    file_t *f = find_file(s, fh);
    if (!f) return -1;
    if (off + cnt > MAX_FILE_SIZE) cnt = MAX_FILE_SIZE - off;
    memcpy(f->data + off, data, cnt);
    if (off + cnt > f->size) f->size = off + cnt;
    return cnt;
}

int nfs_getsize(nfs_server_t *s, nfs_fh_t *fh, uint32_t *size_out) {
    file_t *f = find_file(s, fh);
    if (!f) return -1;
    *size_out = f->size;
    return 0;
}
"""
def get_reference_answer(): return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

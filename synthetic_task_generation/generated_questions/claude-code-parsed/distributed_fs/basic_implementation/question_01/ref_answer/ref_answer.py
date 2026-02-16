#!/usr/bin/env python3
"""Reference answer for NFS File Handle Manager Implementation"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void nfs_server_init(nfs_server_t *server, uint32_t volume_id) {
    server->volume_id = volume_id;
    server->next_inode = 1;
    server->file_count = 0;
    memset(server->files, 0, sizeof(server->files));
}

int nfs_create_file(nfs_server_t *server, const char *filename, nfs_fh_t *fh_out) {
    if (server->file_count >= MAX_FILES) return -1;

    int slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (!server->files[i].in_use) { slot = i; break; }
    }
    if (slot < 0) return -1;

    file_entry_t *e = &server->files[slot];
    e->inode = server->next_inode++;
    e->generation = 1;
    strncpy(e->filename, filename, 63);
    e->filename[63] = 0;
    e->in_use = true;
    server->file_count++;

    fh_out->volume_id = server->volume_id;
    fh_out->inode_num = e->inode;
    fh_out->generation = e->generation;
    return 0;
}

int nfs_lookup(nfs_server_t *server, const char *filename, nfs_fh_t *fh_out) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (server->files[i].in_use && strcmp(server->files[i].filename, filename) == 0) {
            fh_out->volume_id = server->volume_id;
            fh_out->inode_num = server->files[i].inode;
            fh_out->generation = server->files[i].generation;
            return 0;
        }
    }
    return -1;
}

int nfs_delete_file(nfs_server_t *server, nfs_fh_t *fh) {
    if (fh->volume_id != server->volume_id) return -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (server->files[i].in_use &&
            server->files[i].inode == fh->inode_num &&
            server->files[i].generation == fh->generation) {
            server->files[i].in_use = false;
            server->files[i].generation++;
            server->file_count--;
            return 0;
        }
    }
    return -1;
}

bool nfs_validate_fh(nfs_server_t *server, nfs_fh_t *fh) {
    if (fh->volume_id != server->volume_id) return false;
    for (int i = 0; i < MAX_FILES; i++) {
        if (server->files[i].in_use &&
            server->files[i].inode == fh->inode_num &&
            server->files[i].generation == fh->generation) {
            return true;
        }
    }
    return false;
}
'''

def get_reference_answer():
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())

#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
void nfs_ns_init(nfs_namespace_t *ns, uint32_t volume_id) {
    ns->volume_id = volume_id;
    ns->next_inode = 2;
    ns->entry_count = 1;
    memset(ns->entries, 0, sizeof(ns->entries));
    ns->entries[0].inode = 1;
    ns->entries[0].parent_inode = 1;
    strcpy(ns->entries[0].name, "/");
    ns->entries[0].type = NFS_DIR;
    ns->entries[0].in_use = true;
}

int nfs_create_entry(nfs_namespace_t *ns, nfs_fh_t *parent_fh, const char *name, nfs_type_t type, nfs_fh_t *fh_out) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (!ns->entries[i].in_use) {
            ns->entries[i].inode = ns->next_inode++;
            ns->entries[i].parent_inode = parent_fh->inode_num;
            strncpy(ns->entries[i].name, name, MAX_NAME - 1);
            ns->entries[i].type = type;
            ns->entries[i].in_use = true;
            ns->entry_count++;
            fh_out->volume_id = ns->volume_id;
            fh_out->inode_num = ns->entries[i].inode;
            fh_out->generation = 1;
            return 0;
        }
    }
    return -1;
}

int nfs_lookup(nfs_namespace_t *ns, nfs_fh_t *dir_fh, const char *name, nfs_fh_t *fh_out) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (ns->entries[i].in_use &&
            ns->entries[i].parent_inode == dir_fh->inode_num &&
            strcmp(ns->entries[i].name, name) == 0) {
            fh_out->volume_id = ns->volume_id;
            fh_out->inode_num = ns->entries[i].inode;
            fh_out->generation = 1;
            return 0;
        }
    }
    return -1;
}

int nfs_resolve_path(nfs_namespace_t *ns, const char *path, nfs_fh_t *fh_out) {
    if (path[0] != '/') return -1;
    nfs_fh_t current;
    nfs_get_root(ns, &current);
    if (strcmp(path, "/") == 0) {
        *fh_out = current;
        return 0;
    }
    char buf[256];
    strncpy(buf, path + 1, 255);
    buf[255] = 0;
    char *token = strtok(buf, "/");
    while (token != NULL) {
        if (nfs_lookup(ns, &current, token, &current) != 0) return -1;
        token = strtok(NULL, "/");
    }
    *fh_out = current;
    return 0;
}

void nfs_get_root(nfs_namespace_t *ns, nfs_fh_t *fh_out) {
    fh_out->volume_id = ns->volume_id;
    fh_out->inode_num = 1;
    fh_out->generation = 1;
}
"""
def get_reference_answer(): return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

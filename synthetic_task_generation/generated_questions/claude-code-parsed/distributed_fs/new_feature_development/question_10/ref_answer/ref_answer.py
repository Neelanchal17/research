#!/usr/bin/env python3
"""Reference answer for Atomic Rename Operation Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
void rename_manager_init(rename_manager_t *mgr) {
    mgr->next_inode = 1;  /* Start from 1, 0 is root */
    mgr->next_op_id = 1;
    mgr->operation_count = 0;

    /* Initialize all inodes as unused */
    for (int i = 0; i < MAX_INODES; i++) {
        mgr->inodes[i].in_use = false;
        for (int j = 0; j < MAX_CHILDREN; j++) {
            mgr->dir_children[i][j].in_use = false;
        }
    }

    /* Initialize root directory (inode 0) */
    mgr->inodes[0].parent_inode = -1;
    strncpy(mgr->inodes[0].name, "/", MAX_NAME_LEN);
    mgr->inodes[0].file_type = FILE_TYPE_DIRECTORY;
    mgr->inodes[0].in_use = true;

    /* Initialize operations as not completed */
    for (int i = 0; i < MAX_OPERATIONS; i++) {
        mgr->operations[i].completed = true;
    }
}

int create_file(rename_manager_t *mgr, int parent_inode, const char *name, int file_type) {
    if (parent_inode < 0 || parent_inode >= MAX_INODES || !mgr->inodes[parent_inode].in_use) {
        return -1;
    }

    /* Allocate new inode */
    int inode = mgr->next_inode;
    if (inode >= MAX_INODES) {
        return -1;
    }
    mgr->next_inode++;

    /* Set up inode info */
    mgr->inodes[inode].parent_inode = parent_inode;
    strncpy(mgr->inodes[inode].name, name, MAX_NAME_LEN - 1);
    mgr->inodes[inode].name[MAX_NAME_LEN - 1] = '\\0';
    mgr->inodes[inode].file_type = file_type;
    mgr->inodes[inode].in_use = true;

    /* Add to parent's children list */
    for (int i = 0; i < MAX_CHILDREN; i++) {
        if (!mgr->dir_children[parent_inode][i].in_use) {
            mgr->dir_children[parent_inode][i].child_inode = inode;
            strncpy(mgr->dir_children[parent_inode][i].name, name, MAX_NAME_LEN - 1);
            mgr->dir_children[parent_inode][i].name[MAX_NAME_LEN - 1] = '\\0';
            mgr->dir_children[parent_inode][i].in_use = true;
            break;
        }
    }

    return inode;
}

int lookup(rename_manager_t *mgr, int parent_inode, const char *name, int *inode_out, int *type_out) {
    if (parent_inode < 0 || parent_inode >= MAX_INODES || !mgr->inodes[parent_inode].in_use) {
        return -1;
    }

    for (int i = 0; i < MAX_CHILDREN; i++) {
        if (mgr->dir_children[parent_inode][i].in_use &&
            strcmp(mgr->dir_children[parent_inode][i].name, name) == 0) {
            int child_inode = mgr->dir_children[parent_inode][i].child_inode;
            if (inode_out) *inode_out = child_inode;
            if (type_out) *type_out = mgr->inodes[child_inode].file_type;
            return 0;
        }
    }

    return -1;  /* Not found */
}

/* Helper: remove entry from directory */
static void remove_entry(rename_manager_t *mgr, int dir_inode, const char *name) {
    for (int i = 0; i < MAX_CHILDREN; i++) {
        if (mgr->dir_children[dir_inode][i].in_use &&
            strcmp(mgr->dir_children[dir_inode][i].name, name) == 0) {
            mgr->dir_children[dir_inode][i].in_use = false;
            break;
        }
    }
}

/* Helper: add entry to directory */
static void add_entry(rename_manager_t *mgr, int dir_inode, const char *name, int child_inode) {
    for (int i = 0; i < MAX_CHILDREN; i++) {
        if (!mgr->dir_children[dir_inode][i].in_use) {
            mgr->dir_children[dir_inode][i].child_inode = child_inode;
            strncpy(mgr->dir_children[dir_inode][i].name, name, MAX_NAME_LEN - 1);
            mgr->dir_children[dir_inode][i].name[MAX_NAME_LEN - 1] = '\\0';
            mgr->dir_children[dir_inode][i].in_use = true;
            break;
        }
    }
}

int is_directory_empty(rename_manager_t *mgr, int dir_inode) {
    if (dir_inode < 0 || dir_inode >= MAX_INODES || !mgr->inodes[dir_inode].in_use) {
        return 1;  /* Non-existent dir is considered empty */
    }

    for (int i = 0; i < MAX_CHILDREN; i++) {
        if (mgr->dir_children[dir_inode][i].in_use) {
            return 0;  /* Not empty */
        }
    }

    return 1;  /* Empty */
}

int get_parent(rename_manager_t *mgr, int inode) {
    if (inode < 0 || inode >= MAX_INODES || !mgr->inodes[inode].in_use) {
        return -1;
    }
    return mgr->inodes[inode].parent_inode;
}

int is_ancestor(rename_manager_t *mgr, int potential_ancestor, int potential_descendant) {
    int current = potential_descendant;
    int visited[MAX_INODES] = {0};

    while (current >= 0 && current < MAX_INODES && !visited[current]) {
        if (current == potential_ancestor) {
            return 1;  /* True */
        }
        visited[current] = 1;
        current = get_parent(mgr, current);
    }

    return 0;  /* False */
}

int rename_file(rename_manager_t *mgr, int src_dir, const char *src_name,
                int dst_dir, const char *dst_name) {
    int src_inode, src_type;
    int dst_inode, dst_type;

    /* Check source exists */
    if (lookup(mgr, src_dir, src_name, &src_inode, &src_type) != 0) {
        return RENAME_SOURCE_NOT_FOUND;
    }

    /* Cycle detection for directories */
    if (src_type == FILE_TYPE_DIRECTORY) {
        if (is_ancestor(mgr, src_inode, dst_dir) || src_inode == dst_dir) {
            return RENAME_CYCLE_DETECTED;
        }
    }

    /* Check destination */
    if (lookup(mgr, dst_dir, dst_name, &dst_inode, &dst_type) == 0) {
        if (dst_type == FILE_TYPE_DIRECTORY) {
            if (!is_directory_empty(mgr, dst_inode)) {
                return RENAME_DEST_EXISTS_DIR;
            }
            /* Remove empty destination directory */
            remove_entry(mgr, dst_dir, dst_name);
            mgr->inodes[dst_inode].in_use = false;
        } else {
            /* Remove destination file */
            remove_entry(mgr, dst_dir, dst_name);
            mgr->inodes[dst_inode].in_use = false;
        }
    }

    /* Log operation */
    if (mgr->operation_count < MAX_OPERATIONS) {
        rename_operation_t *op = &mgr->operations[mgr->operation_count];
        op->op_id = mgr->next_op_id++;
        op->src_dir_inode = src_dir;
        strncpy(op->src_name, src_name, MAX_NAME_LEN - 1);
        op->src_name[MAX_NAME_LEN - 1] = '\\0';
        op->dst_dir_inode = dst_dir;
        strncpy(op->dst_name, dst_name, MAX_NAME_LEN - 1);
        op->dst_name[MAX_NAME_LEN - 1] = '\\0';
        op->timestamp = get_current_time();
        op->completed = false;
        mgr->operation_count++;

        /* Perform rename */
        remove_entry(mgr, src_dir, src_name);
        add_entry(mgr, dst_dir, dst_name, src_inode);

        /* Update inode parent info */
        mgr->inodes[src_inode].parent_inode = dst_dir;
        strncpy(mgr->inodes[src_inode].name, dst_name, MAX_NAME_LEN - 1);
        mgr->inodes[src_inode].name[MAX_NAME_LEN - 1] = '\\0';

        op->completed = true;
    }

    return RENAME_SUCCESS;
}

int list_directory(rename_manager_t *mgr, int dir_inode, dir_entry_t *entries, int max_entries) {
    if (dir_inode < 0 || dir_inode >= MAX_INODES || !mgr->inodes[dir_inode].in_use) {
        return 0;
    }

    int count = 0;
    for (int i = 0; i < MAX_CHILDREN && count < max_entries; i++) {
        if (mgr->dir_children[dir_inode][i].in_use) {
            int child_inode = mgr->dir_children[dir_inode][i].child_inode;
            strncpy(entries[count].name, mgr->dir_children[dir_inode][i].name, MAX_NAME_LEN);
            entries[count].inode_num = child_inode;
            entries[count].file_type = mgr->inodes[child_inode].file_type;
            count++;
        }
    }

    return count;
}

int delete_file(rename_manager_t *mgr, int parent_inode, const char *name) {
    int inode, ftype;

    if (lookup(mgr, parent_inode, name, &inode, &ftype) != 0) {
        return -1;  /* Not found */
    }

    if (ftype == FILE_TYPE_DIRECTORY && !is_directory_empty(mgr, inode)) {
        return -1;  /* Cannot delete non-empty directory */
    }

    remove_entry(mgr, parent_inode, name);
    mgr->inodes[inode].in_use = false;

    return 0;
}

int get_pending_operations(rename_manager_t *mgr, rename_operation_t *ops, int max_ops) {
    int count = 0;

    for (int i = 0; i < mgr->operation_count && count < max_ops; i++) {
        if (!mgr->operations[i].completed) {
            ops[count] = mgr->operations[i];
            count++;
        }
    }

    return count;
}

int recover_operation(rename_manager_t *mgr, int op_id) {
    for (int i = 0; i < mgr->operation_count; i++) {
        if (mgr->operations[i].op_id == op_id && !mgr->operations[i].completed) {
            mgr->operations[i].completed = true;
            return 0;
        }
    }

    return -1;  /* Not found or already completed */
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

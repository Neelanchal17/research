#!/usr/bin/env python3
"""Reference answer for Symbolic Links Support Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find entry by inode */
static file_entry_t* find_entry_by_inode(symlink_manager_t *mgr, int inode) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (mgr->entries[i].in_use && mgr->entries[i].handle.inode_num == inode) {
            return &mgr->entries[i];
        }
    }
    return NULL;
}

/* Helper function to find directory entry by (parent_inode, name) */
static int find_dir_entry(symlink_manager_t *mgr, int parent_inode, const char *name) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (mgr->dir_entries[i].in_use &&
            mgr->dir_entries[i].parent_inode == parent_inode &&
            strcmp(mgr->dir_entries[i].name, name) == 0) {
            return mgr->dir_entries[i].inode;
        }
    }
    return -1;
}

/* Helper function to allocate a new inode */
static int allocate_inode(symlink_manager_t *mgr) {
    int inode = mgr->next_inode;
    mgr->next_inode++;
    return inode;
}

/* Helper function to find free entry slot */
static int find_free_entry_slot(symlink_manager_t *mgr) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (!mgr->entries[i].in_use) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find free dir entry slot */
static int find_free_dir_entry_slot(symlink_manager_t *mgr) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (!mgr->dir_entries[i].in_use) {
            return i;
        }
    }
    return -1;
}

void symlink_manager_init(symlink_manager_t *mgr, int max_symlink_depth) {
    mgr->max_symlink_depth = max_symlink_depth;
    mgr->next_inode = 1;

    /* Initialize all entries as not in use */
    for (int i = 0; i < MAX_ENTRIES; i++) {
        mgr->entries[i].in_use = false;
        mgr->dir_entries[i].in_use = false;
    }

    /* Create root directory at inode 0 */
    mgr->entries[0].handle.volume_id = DEFAULT_VOLUME_ID;
    mgr->entries[0].handle.inode_num = 0;
    mgr->entries[0].handle.generation = 1;
    strncpy(mgr->entries[0].name, "/", MAX_NAME_LEN);
    mgr->entries[0].file_type = FILE_TYPE_DIRECTORY;
    mgr->entries[0].parent_inode = -1;
    mgr->entries[0].target_path[0] = '\\0';
    mgr->entries[0].in_use = true;
}

int create_symlink(symlink_manager_t *mgr, int parent_inode, const char *name,
                   const char *target_path, file_handle_t *fh_out) {
    int slot = find_free_entry_slot(mgr);
    if (slot < 0) return -1;

    int dir_slot = find_free_dir_entry_slot(mgr);
    if (dir_slot < 0) return -1;

    int inode = allocate_inode(mgr);

    file_entry_t *entry = &mgr->entries[slot];
    entry->handle.volume_id = DEFAULT_VOLUME_ID;
    entry->handle.inode_num = inode;
    entry->handle.generation = 1;
    strncpy(entry->name, name, MAX_NAME_LEN - 1);
    entry->name[MAX_NAME_LEN - 1] = '\\0';
    entry->file_type = FILE_TYPE_SYMLINK;
    entry->parent_inode = parent_inode;
    strncpy(entry->target_path, target_path, MAX_PATH_LEN - 1);
    entry->target_path[MAX_PATH_LEN - 1] = '\\0';
    entry->in_use = true;

    /* Add directory entry */
    mgr->dir_entries[dir_slot].parent_inode = parent_inode;
    strncpy(mgr->dir_entries[dir_slot].name, name, MAX_NAME_LEN - 1);
    mgr->dir_entries[dir_slot].name[MAX_NAME_LEN - 1] = '\\0';
    mgr->dir_entries[dir_slot].inode = inode;
    mgr->dir_entries[dir_slot].in_use = true;

    if (fh_out) {
        *fh_out = entry->handle;
    }
    return 0;
}

int read_symlink(symlink_manager_t *mgr, file_handle_t *handle, char *target_path_out) {
    file_entry_t *entry = find_entry_by_inode(mgr, handle->inode_num);
    if (!entry || entry->file_type != FILE_TYPE_SYMLINK) {
        return -1;
    }
    strncpy(target_path_out, entry->target_path, MAX_PATH_LEN);
    return 0;
}

int is_symlink(symlink_manager_t *mgr, file_handle_t *handle) {
    file_entry_t *entry = find_entry_by_inode(mgr, handle->inode_num);
    return (entry != NULL && entry->file_type == FILE_TYPE_SYMLINK) ? 1 : 0;
}

/* Forward declaration for mutual recursion */
int resolve_path(symlink_manager_t *mgr, const char *path, int follow_final_symlink,
                 file_handle_t *handle_out, int *is_symlink_out);

int resolve_symlink(symlink_manager_t *mgr, file_handle_t *handle,
                    file_handle_t *target_handle_out,
                    char paths_followed[][MAX_PATH_LEN], int *paths_count_out) {
    *paths_count_out = 0;
    file_handle_t current_handle = *handle;
    int depth = 0;

    while (depth < mgr->max_symlink_depth) {
        if (!is_symlink(mgr, &current_handle)) {
            *target_handle_out = current_handle;
            return 0;
        }

        char target[MAX_PATH_LEN];
        if (read_symlink(mgr, &current_handle, target) != 0) {
            return -1;
        }

        /* Check for loop */
        for (int i = 0; i < *paths_count_out; i++) {
            if (strcmp(paths_followed[i], target) == 0) {
                return -1;  /* Loop detected */
            }
        }

        strncpy(paths_followed[*paths_count_out], target, MAX_PATH_LEN);
        (*paths_count_out)++;

        int is_sym;
        if (resolve_path(mgr, target, 0, &current_handle, &is_sym) != 0) {
            return -1;  /* Broken link */
        }

        depth++;
    }

    return -1;  /* Max depth exceeded */
}

int resolve_path(symlink_manager_t *mgr, const char *path, int follow_final_symlink,
                 file_handle_t *handle_out, int *is_symlink_out) {
    if (!path || strlen(path) == 0) {
        return -1;
    }

    *is_symlink_out = 0;

    /* Handle root path */
    if (strlen(path) == 1 && path[0] == '/') {
        file_entry_t *root = find_entry_by_inode(mgr, 0);
        if (root) {
            *handle_out = root->handle;
            return 0;
        }
        return -1;
    }

    /* Parse path components */
    char path_copy[MAX_PATH_LEN];
    strncpy(path_copy, path, MAX_PATH_LEN - 1);
    path_copy[MAX_PATH_LEN - 1] = '\\0';

    char *components[MAX_ENTRIES];
    int num_components = 0;

    char *token = strtok(path_copy, "/");
    while (token != NULL && num_components < MAX_ENTRIES) {
        if (strlen(token) > 0) {
            components[num_components++] = token;
        }
        token = strtok(NULL, "/");
    }

    if (num_components == 0) {
        file_entry_t *root = find_entry_by_inode(mgr, 0);
        if (root) {
            *handle_out = root->handle;
            return 0;
        }
        return -1;
    }

    int current_inode = 0;  /* Start at root */
    int symlink_depth = 0;

    for (int i = 0; i < num_components; i++) {
        int is_final = (i == num_components - 1);

        file_entry_t *entry = find_entry_by_inode(mgr, current_inode);
        if (!entry) {
            return -1;
        }

        /* If current is a symlink (and not root), resolve it */
        if (entry->file_type == FILE_TYPE_SYMLINK && current_inode != 0) {
            symlink_depth++;
            if (symlink_depth > mgr->max_symlink_depth) {
                return -1;
            }
            file_handle_t resolved;
            int is_sym;
            if (resolve_path(mgr, entry->target_path, 1, &resolved, &is_sym) != 0) {
                return -1;
            }
            current_inode = resolved.inode_num;
            entry = find_entry_by_inode(mgr, current_inode);
        }

        if (entry->file_type != FILE_TYPE_DIRECTORY) {
            return -1;
        }

        /* Look up next component */
        int next_inode = find_dir_entry(mgr, current_inode, components[i]);
        if (next_inode < 0) {
            return -1;
        }

        current_inode = next_inode;
    }

    /* Handle final component */
    file_entry_t *final_entry = find_entry_by_inode(mgr, current_inode);
    if (!final_entry) {
        return -1;
    }

    int is_sym = (final_entry->file_type == FILE_TYPE_SYMLINK) ? 1 : 0;
    *is_symlink_out = is_sym;

    if (is_sym && follow_final_symlink) {
        char paths[MAX_ENTRIES][MAX_PATH_LEN];
        int count;
        if (resolve_symlink(mgr, &final_entry->handle, handle_out, paths, &count) != 0) {
            return -1;
        }
        *is_symlink_out = 0;
        return 0;
    }

    *handle_out = final_entry->handle;
    return 0;
}

int create_directory(symlink_manager_t *mgr, int parent_inode, const char *name,
                     file_handle_t *fh_out) {
    int slot = find_free_entry_slot(mgr);
    if (slot < 0) return -1;

    int dir_slot = find_free_dir_entry_slot(mgr);
    if (dir_slot < 0) return -1;

    int inode = allocate_inode(mgr);

    file_entry_t *entry = &mgr->entries[slot];
    entry->handle.volume_id = DEFAULT_VOLUME_ID;
    entry->handle.inode_num = inode;
    entry->handle.generation = 1;
    strncpy(entry->name, name, MAX_NAME_LEN - 1);
    entry->name[MAX_NAME_LEN - 1] = '\\0';
    entry->file_type = FILE_TYPE_DIRECTORY;
    entry->parent_inode = parent_inode;
    entry->target_path[0] = '\\0';
    entry->in_use = true;

    /* Add directory entry */
    mgr->dir_entries[dir_slot].parent_inode = parent_inode;
    strncpy(mgr->dir_entries[dir_slot].name, name, MAX_NAME_LEN - 1);
    mgr->dir_entries[dir_slot].name[MAX_NAME_LEN - 1] = '\\0';
    mgr->dir_entries[dir_slot].inode = inode;
    mgr->dir_entries[dir_slot].in_use = true;

    if (fh_out) {
        *fh_out = entry->handle;
    }
    return 0;
}

int create_file(symlink_manager_t *mgr, int parent_inode, const char *name,
                file_handle_t *fh_out) {
    int slot = find_free_entry_slot(mgr);
    if (slot < 0) return -1;

    int dir_slot = find_free_dir_entry_slot(mgr);
    if (dir_slot < 0) return -1;

    int inode = allocate_inode(mgr);

    file_entry_t *entry = &mgr->entries[slot];
    entry->handle.volume_id = DEFAULT_VOLUME_ID;
    entry->handle.inode_num = inode;
    entry->handle.generation = 1;
    strncpy(entry->name, name, MAX_NAME_LEN - 1);
    entry->name[MAX_NAME_LEN - 1] = '\\0';
    entry->file_type = FILE_TYPE_REGULAR;
    entry->parent_inode = parent_inode;
    entry->target_path[0] = '\\0';
    entry->in_use = true;

    /* Add directory entry */
    mgr->dir_entries[dir_slot].parent_inode = parent_inode;
    strncpy(mgr->dir_entries[dir_slot].name, name, MAX_NAME_LEN - 1);
    mgr->dir_entries[dir_slot].name[MAX_NAME_LEN - 1] = '\\0';
    mgr->dir_entries[dir_slot].inode = inode;
    mgr->dir_entries[dir_slot].in_use = true;

    if (fh_out) {
        *fh_out = entry->handle;
    }
    return 0;
}

int lookup(symlink_manager_t *mgr, int parent_inode, const char *name,
           file_handle_t *fh_out) {
    int inode = find_dir_entry(mgr, parent_inode, name);
    if (inode < 0) {
        return -1;
    }
    file_entry_t *entry = find_entry_by_inode(mgr, inode);
    if (!entry) {
        return -1;
    }
    *fh_out = entry->handle;
    return 0;
}

int delete_symlink(symlink_manager_t *mgr, file_handle_t *handle) {
    file_entry_t *entry = find_entry_by_inode(mgr, handle->inode_num);
    if (!entry || entry->file_type != FILE_TYPE_SYMLINK) {
        return -1;
    }

    /* Remove from directory entries */
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (mgr->dir_entries[i].in_use &&
            mgr->dir_entries[i].parent_inode == entry->parent_inode &&
            strcmp(mgr->dir_entries[i].name, entry->name) == 0) {
            mgr->dir_entries[i].in_use = false;
            break;
        }
    }

    entry->in_use = false;
    return 0;
}

int get_symlink_chain(symlink_manager_t *mgr, file_handle_t *handle,
                      char paths[][MAX_PATH_LEN]) {
    file_handle_t resolved;
    int count;
    resolve_symlink(mgr, handle, &resolved, paths, &count);
    return count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

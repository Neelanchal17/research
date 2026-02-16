#!/usr/bin/env python3
"""Reference answer for Extended Attributes (xattr) Support Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Find an existing xattr entry */
static xattr_entry_t* find_xattr(xattr_manager_t *mgr, uint32_t inode_num,
                                  int namespace, const char *name) {
    for (int i = 0; i < MAX_XATTRS; i++) {
        xattr_entry_t *entry = &mgr->entries[i];
        if (entry->in_use && entry->inode_num == inode_num &&
            entry->namespace == namespace && strcmp(entry->name, name) == 0) {
            return entry;
        }
    }
    return NULL;
}

/* Count xattrs for a specific inode */
static int count_xattrs_for_inode(xattr_manager_t *mgr, uint32_t inode_num) {
    int count = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (mgr->entries[i].in_use && mgr->entries[i].inode_num == inode_num) {
            count++;
        }
    }
    return count;
}

void xattr_manager_init(xattr_manager_t *mgr, int max_name_len, int max_value_size,
                        int max_attrs_per_file) {
    mgr->max_name_len = max_name_len;
    mgr->max_value_size = max_value_size;
    mgr->max_attrs_per_file = max_attrs_per_file;
    for (int i = 0; i < MAX_XATTRS; i++) {
        mgr->entries[i].in_use = false;
    }
}

int xattr_setxattr(xattr_manager_t *mgr, uint32_t inode_num, int namespace,
                   const char *name, const uint8_t *value, int value_len, int flags) {
    /* Check size limits */
    if ((int)strlen(name) > mgr->max_name_len || value_len > mgr->max_value_size) {
        return -1;
    }

    xattr_entry_t *existing = find_xattr(mgr, inode_num, namespace, name);

    /* Handle flags */
    if ((flags & XATTR_CREATE) && existing != NULL) {
        return -1;  /* Exists but CREATE flag set */
    }
    if ((flags & XATTR_REPLACE) && existing == NULL) {
        return -1;  /* Doesn't exist but REPLACE flag set */
    }

    /* Check max attrs per file */
    if (existing == NULL) {
        int count = count_xattrs_for_inode(mgr, inode_num);
        if (count >= mgr->max_attrs_per_file) {
            return -1;
        }
    }

    /* If updating existing entry */
    if (existing != NULL) {
        memcpy(existing->value, value, value_len);
        existing->value_len = value_len;
        return 0;
    }

    /* Find empty slot for new entry */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (!mgr->entries[i].in_use) {
            xattr_entry_t *entry = &mgr->entries[i];
            entry->inode_num = inode_num;
            entry->namespace = namespace;
            strncpy(entry->name, name, MAX_NAME_LEN);
            entry->name[MAX_NAME_LEN] = '\\0';
            memcpy(entry->value, value, value_len);
            entry->value_len = value_len;
            entry->in_use = true;
            return 0;
        }
    }

    return -1;  /* No empty slot */
}

int xattr_getxattr(xattr_manager_t *mgr, uint32_t inode_num, int namespace,
                   const char *name, uint8_t *value_out) {
    xattr_entry_t *entry = find_xattr(mgr, inode_num, namespace, name);
    if (entry == NULL) {
        return -1;
    }
    memcpy(value_out, entry->value, entry->value_len);
    return entry->value_len;
}

int xattr_removexattr(xattr_manager_t *mgr, uint32_t inode_num, int namespace,
                      const char *name) {
    xattr_entry_t *entry = find_xattr(mgr, inode_num, namespace, name);
    if (entry == NULL) {
        return -1;
    }
    entry->in_use = false;
    return 0;
}

int xattr_listxattr(xattr_manager_t *mgr, uint32_t inode_num, int filter_ns,
                    char names_out[][MAX_XATTR_FULLNAME]) {
    int count = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        xattr_entry_t *entry = &mgr->entries[i];
        if (entry->in_use && entry->inode_num == inode_num) {
            if (filter_ns < 0 || entry->namespace == filter_ns) {
                snprintf(names_out[count], MAX_XATTR_FULLNAME, "%s.%s",
                         namespace_names[entry->namespace], entry->name);
                count++;
            }
        }
    }
    return count;
}

int xattr_getxattr_size(xattr_manager_t *mgr, uint32_t inode_num, int namespace,
                        const char *name) {
    xattr_entry_t *entry = find_xattr(mgr, inode_num, namespace, name);
    if (entry == NULL) {
        return -1;
    }
    return entry->value_len;
}

int xattr_copy_xattrs(xattr_manager_t *mgr, uint32_t src_inode, uint32_t dst_inode) {
    int count = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        xattr_entry_t *entry = &mgr->entries[i];
        if (entry->in_use && entry->inode_num == src_inode) {
            if (xattr_setxattr(mgr, dst_inode, entry->namespace, entry->name,
                               entry->value, entry->value_len, 0) == 0) {
                count++;
            }
        }
    }
    return count;
}

int xattr_compare_and_swap(xattr_manager_t *mgr, uint32_t inode_num, int namespace,
                           const char *name, const uint8_t *expected, int expected_len,
                           const uint8_t *new_value, int new_value_len) {
    xattr_entry_t *entry = find_xattr(mgr, inode_num, namespace, name);
    if (entry == NULL) {
        return -1;
    }
    if (entry->value_len != expected_len ||
        memcmp(entry->value, expected, expected_len) != 0) {
        return -1;
    }
    memcpy(entry->value, new_value, new_value_len);
    entry->value_len = new_value_len;
    return 0;
}

int xattr_get_total_size(xattr_manager_t *mgr, uint32_t inode_num) {
    int total = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        xattr_entry_t *entry = &mgr->entries[i];
        if (entry->in_use && entry->inode_num == inode_num) {
            total += entry->value_len;
        }
    }
    return total;
}

int xattr_has_xattr(xattr_manager_t *mgr, uint32_t inode_num, int namespace,
                    const char *name) {
    return find_xattr(mgr, inode_num, namespace, name) != NULL ? 1 : 0;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

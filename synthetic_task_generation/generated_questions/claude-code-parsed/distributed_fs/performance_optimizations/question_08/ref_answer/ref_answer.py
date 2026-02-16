#!/usr/bin/env python3
"""Reference answer for Optimize File Handle Validation with Hash Table"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
void validator_init(file_handle_validator_t *validator, int hash_table_size) {
    validator->hash_table_size = hash_table_size;
    validator->validation_count = 0;
    validator->validation_time_ms = 0.0;
    validator->next_inode = 1;
    for (int i = 0; i < MAX_FILES; i++) {
        validator->files[i].in_use = false;
    }
}

/* Hash function for inode lookup */
static int hash_inode(file_handle_validator_t *validator, uint32_t inode) {
    return inode % validator->hash_table_size;
}

/* Find entry by inode using hash table with linear probing */
static file_entry_t* find_entry_by_inode(file_handle_validator_t *validator, uint32_t inode) {
    int start = hash_inode(validator, inode);
    for (int i = 0; i < MAX_FILES; i++) {
        int idx = (start + i) % MAX_FILES;
        file_entry_t *entry = &validator->files[idx];
        if (!entry->in_use) {
            return NULL;  /* Empty slot means not found */
        }
        if (entry->inode == inode) {
            return entry;
        }
    }
    return NULL;
}

int create_file(file_handle_validator_t *validator, const char *name, int size,
                uint32_t *inode_out, uint32_t *generation_out) {
    uint32_t inode = validator->next_inode++;
    int start = hash_inode(validator, inode);

    /* Find empty slot using linear probing */
    for (int i = 0; i < MAX_FILES; i++) {
        int idx = (start + i) % MAX_FILES;
        file_entry_t *entry = &validator->files[idx];
        if (!entry->in_use) {
            entry->inode = inode;
            entry->generation = 1;
            strncpy(entry->name, name, MAX_FILENAME - 1);
            entry->name[MAX_FILENAME - 1] = '\\0';
            entry->size = size;
            entry->in_use = true;

            if (inode_out) *inode_out = inode;
            if (generation_out) *generation_out = 1;
            return 0;
        }
    }

    return -1;  /* No space available */
}

int delete_file(file_handle_validator_t *validator, uint32_t inode, uint32_t generation) {
    file_entry_t *entry = find_entry_by_inode(validator, inode);
    if (entry && entry->generation == generation) {
        /* Increment generation to invalidate old handles */
        entry->generation++;
        return 0;
    }
    return -1;  /* Not found or generation mismatch */
}

int validate_handle(file_handle_validator_t *validator, uint32_t inode, uint32_t generation,
                    file_entry_t *entry_out) {
    double start = get_time_ms();
    validator->validation_count++;

    file_entry_t *entry = find_entry_by_inode(validator, inode);
    if (entry && entry->generation == generation) {
        double elapsed = get_time_ms() - start;
        validator->validation_time_ms += elapsed;
        if (entry_out) {
            *entry_out = *entry;
        }
        return 0;
    }

    double elapsed = get_time_ms() - start;
    validator->validation_time_ms += elapsed;
    return -1;  /* Invalid handle */
}

void get_stats(file_handle_validator_t *validator, validation_stats_t *stats_out) {
    stats_out->validation_count = validator->validation_count;
    stats_out->total_validation_time_ms = validator->validation_time_ms;
    stats_out->avg_validation_time_ms = validator->validation_time_ms /
        (validator->validation_count > 0 ? validator->validation_count : 1);
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

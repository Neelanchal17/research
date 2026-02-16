#!/usr/bin/env python3
"""Reference answer for Reduce Lock Contention in Concurrent File Access"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find a file entry by path */
static file_entry_t *find_file(file_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->files[i].in_use && strcmp(mgr->files[i].path, path) == 0) {
            return &mgr->files[i];
        }
    }
    return NULL;
}

/* Helper function to find or create a file entry */
static file_entry_t *find_or_create_file(file_manager_t *mgr, const char *path) {
    /* First check if file exists */
    file_entry_t *entry = find_file(mgr, path);
    if (entry != NULL) {
        return entry;
    }

    /* Find empty slot and create new entry */
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->files[i].in_use) {
            mgr->files[i].in_use = true;
            strncpy(mgr->files[i].path, path, MAX_PATH - 1);
            mgr->files[i].path[MAX_PATH - 1] = '\\0';
            mgr->files[i].size = 0;
            pthread_rwlock_init(&mgr->files[i].lock, NULL);
            return &mgr->files[i];
        }
    }

    return NULL;  /* No available slot */
}

void file_manager_init(file_manager_t *mgr, double operation_time_ms) {
    mgr->operation_time_ms = operation_time_ms;
    mgr->read_count = 0;
    mgr->write_count = 0;
    pthread_mutex_init(&mgr->stats_lock, NULL);
    pthread_mutex_init(&mgr->files_lock, NULL);

    for (int i = 0; i < MAX_FILES; i++) {
        mgr->files[i].in_use = false;
    }
}

int file_read(file_manager_t *mgr, const char *path, char *data_out, int *size_out) {
    /* Get file entry with files_lock to ensure thread-safe lookup */
    pthread_mutex_lock(&mgr->files_lock);
    file_entry_t *entry = find_file(mgr, path);
    pthread_mutex_unlock(&mgr->files_lock);

    if (entry == NULL) {
        return -1;  /* File not found */
    }

    /* Acquire read lock on the specific file - allows concurrent reads */
    pthread_rwlock_rdlock(&entry->lock);

    /* Simulate operation time */
    sleep_ms(mgr->operation_time_ms);

    /* Copy data out */
    memcpy(data_out, entry->data, entry->size);
    *size_out = entry->size;

    /* Update stats */
    pthread_mutex_lock(&mgr->stats_lock);
    mgr->read_count++;
    pthread_mutex_unlock(&mgr->stats_lock);

    pthread_rwlock_unlock(&entry->lock);

    return 0;
}

int file_write(file_manager_t *mgr, const char *path, const char *data, int size) {
    if (size > MAX_DATA) {
        return -1;
    }

    /* Get or create file entry with files_lock */
    pthread_mutex_lock(&mgr->files_lock);
    file_entry_t *entry = find_or_create_file(mgr, path);
    pthread_mutex_unlock(&mgr->files_lock);

    if (entry == NULL) {
        return -1;  /* No available slot */
    }

    /* Acquire write lock on the specific file - exclusive access */
    pthread_rwlock_wrlock(&entry->lock);

    /* Simulate operation time */
    sleep_ms(mgr->operation_time_ms);

    /* Write data */
    memcpy(entry->data, data, size);
    entry->size = size;

    /* Update stats */
    pthread_mutex_lock(&mgr->stats_lock);
    mgr->write_count++;
    pthread_mutex_unlock(&mgr->stats_lock);

    pthread_rwlock_unlock(&entry->lock);

    return 0;
}

void file_get_stats(file_manager_t *mgr, int *read_count, int *write_count) {
    pthread_mutex_lock(&mgr->stats_lock);
    *read_count = mgr->read_count;
    *write_count = mgr->write_count;
    pthread_mutex_unlock(&mgr->stats_lock);
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

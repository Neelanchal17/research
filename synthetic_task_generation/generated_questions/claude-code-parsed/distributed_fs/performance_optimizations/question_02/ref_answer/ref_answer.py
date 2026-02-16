#!/usr/bin/env python3
"""Reference answer for Batch Multiple Small NFS Writes"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Forward declaration */
void flush_writes(write_manager_t *mgr);

/* Helper: find or create file buffer for a path */
static int get_file_buffer_idx(write_manager_t *mgr, const char *path, bool create) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->file_buffers[i].in_use && strcmp(mgr->file_buffers[i].path, path) == 0) {
            return i;
        }
    }
    if (!create) return -1;

    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->file_buffers[i].in_use) {
            file_buffer_t *fb = &mgr->file_buffers[i];
            strncpy(fb->path, path, MAX_PATH - 1);
            fb->path[MAX_PATH - 1] = '\\0';
            fb->write_count = 0;
            fb->in_use = true;
            return i;
        }
    }
    return -1;
}

/* Helper: find server file for a path */
static server_file_t *get_server_file(write_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use && strcmp(mgr->server_files[i].path, path) == 0) {
            return &mgr->server_files[i];
        }
    }
    return NULL;
}

/* Helper: sort pending writes by offset using simple bubble sort */
static void sort_writes_for_file(write_manager_t *mgr, int file_idx, int *indices, int count) {
    /* indices array contains indices into pending_writes for the given file */
    for (int i = 0; i < count - 1; i++) {
        for (int j = 0; j < count - i - 1; j++) {
            if (mgr->pending_writes[indices[j]].offset > mgr->pending_writes[indices[j+1]].offset) {
                int temp = indices[j];
                indices[j] = indices[j+1];
                indices[j+1] = temp;
            }
        }
    }
}

/* Flush writes for a single file with coalescing */
static void flush_file(write_manager_t *mgr, int file_idx) {
    if (file_idx < 0 || !mgr->file_buffers[file_idx].in_use) return;
    if (mgr->file_buffers[file_idx].write_count == 0) return;

    const char *path = mgr->file_buffers[file_idx].path;

    /* Collect indices of pending writes for this file */
    int indices[MAX_PENDING_WRITES];
    int count = 0;
    for (int i = 0; i < MAX_PENDING_WRITES; i++) {
        if (mgr->pending_writes[i].in_use && mgr->pending_writes[i].file_idx == file_idx) {
            indices[count++] = i;
        }
    }

    if (count == 0) return;

    /* Sort by offset */
    sort_writes_for_file(mgr, file_idx, indices, count);

    /* Coalesce and send writes */
    unsigned char coalesced[MAX_FILE_SIZE];
    size_t current_offset = 0;
    size_t current_len = 0;
    bool have_data = false;

    for (int i = 0; i < count; i++) {
        pending_write_t *pw = &mgr->pending_writes[indices[i]];

        if (!have_data) {
            /* Start new coalesced write */
            current_offset = pw->offset;
            memcpy(coalesced, pw->data, pw->len);
            current_len = pw->len;
            have_data = true;
        } else if (pw->offset <= current_offset + current_len) {
            /* Adjacent or overlapping - extend current write */
            size_t extend_start = pw->offset - current_offset;
            size_t new_end = pw->offset + pw->len;
            size_t current_end = current_offset + current_len;

            if (new_end > current_end) {
                /* Need to extend */
                memcpy(coalesced + extend_start, pw->data, pw->len);
                current_len = extend_start + pw->len;
            } else {
                /* Fully contained - just overwrite */
                memcpy(coalesced + extend_start, pw->data, pw->len);
            }
        } else {
            /* Gap - send current and start new */
            server_write(mgr, path, current_offset, coalesced, current_len);
            current_offset = pw->offset;
            memcpy(coalesced, pw->data, pw->len);
            current_len = pw->len;
        }

        /* Clear pending write */
        mgr->current_buffer_size -= pw->len;
        pw->in_use = false;
    }

    /* Send final coalesced write */
    if (have_data && current_len > 0) {
        server_write(mgr, path, current_offset, coalesced, current_len);
    }

    mgr->file_buffers[file_idx].write_count = 0;
    mgr->file_buffers[file_idx].in_use = false;
}

void write_manager_init(write_manager_t *mgr, double server_latency_ms,
                        size_t max_buffer_size, size_t small_write_threshold) {
    mgr->server_latency_ms = server_latency_ms;
    mgr->max_buffer_size = max_buffer_size;
    mgr->small_write_threshold = small_write_threshold;
    mgr->current_buffer_size = 0;
    mgr->write_rpc_count = 0;
    mgr->bytes_written = 0;

    for (int i = 0; i < MAX_FILES; i++) {
        mgr->file_buffers[i].in_use = false;
        mgr->file_buffers[i].write_count = 0;
        mgr->server_files[i].in_use = false;
    }
    for (int i = 0; i < MAX_PENDING_WRITES; i++) {
        mgr->pending_writes[i].in_use = false;
    }
}

int write_data(write_manager_t *mgr, const char *path, size_t offset,
               const unsigned char *data, size_t len) {
    /* Cap write size */
    if (len > MAX_SMALL_WRITE) {
        len = MAX_SMALL_WRITE;
    }

    if (len >= mgr->small_write_threshold) {
        /* Large write - flush file buffer first, then write directly */
        int file_idx = get_file_buffer_idx(mgr, path, false);
        if (file_idx >= 0 && mgr->file_buffers[file_idx].write_count > 0) {
            flush_file(mgr, file_idx);
        }
        server_write(mgr, path, offset, data, len);
        return 0;
    }

    /* Small write - buffer it */
    int file_idx = get_file_buffer_idx(mgr, path, true);
    if (file_idx < 0) return -1;

    /* Find empty slot for pending write */
    pending_write_t *pw = NULL;
    for (int i = 0; i < MAX_PENDING_WRITES; i++) {
        if (!mgr->pending_writes[i].in_use) {
            pw = &mgr->pending_writes[i];
            break;
        }
    }
    if (!pw) {
        /* No space - flush all and retry */
        flush_writes(mgr);
        file_idx = get_file_buffer_idx(mgr, path, true);
        if (file_idx < 0) return -1;
        for (int i = 0; i < MAX_PENDING_WRITES; i++) {
            if (!mgr->pending_writes[i].in_use) {
                pw = &mgr->pending_writes[i];
                break;
            }
        }
        if (!pw) return -1;
    }

    pw->file_idx = file_idx;
    pw->offset = offset;
    pw->len = len;
    memcpy(pw->data, data, len);
    pw->in_use = true;
    mgr->file_buffers[file_idx].write_count++;
    mgr->current_buffer_size += len;

    /* Auto-flush if buffer is full */
    if (mgr->current_buffer_size >= mgr->max_buffer_size) {
        flush_writes(mgr);
    }

    return 0;
}

void flush_writes(write_manager_t *mgr) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->file_buffers[i].in_use && mgr->file_buffers[i].write_count > 0) {
            flush_file(mgr, i);
        }
    }
}

size_t read_data(write_manager_t *mgr, const char *path, size_t offset,
                 size_t len, unsigned char *out_data) {
    /* Start with server file data */
    unsigned char file_data[MAX_FILE_SIZE];
    size_t file_size = 0;
    memset(file_data, 0, MAX_FILE_SIZE);

    server_file_t *sf = get_server_file(mgr, path);
    if (sf) {
        memcpy(file_data, sf->data, sf->size);
        file_size = sf->size;
    }

    /* Apply buffered writes */
    int file_idx = get_file_buffer_idx(mgr, path, false);
    if (file_idx >= 0) {
        for (int i = 0; i < MAX_PENDING_WRITES; i++) {
            pending_write_t *pw = &mgr->pending_writes[i];
            if (!pw->in_use || pw->file_idx != file_idx) continue;

            size_t end = pw->offset + pw->len;
            if (end > file_size) {
                file_size = end;
            }
            if (end <= MAX_FILE_SIZE) {
                memcpy(file_data + pw->offset, pw->data, pw->len);
            }
        }
    }

    /* Return requested range */
    if (offset >= file_size) {
        return 0;
    }

    size_t available = file_size - offset;
    size_t to_read = (len < available) ? len : available;
    memcpy(out_data, file_data + offset, to_read);
    return to_read;
}

void get_stats(write_manager_t *mgr, write_stats_t *stats) {
    stats->write_rpc_count = mgr->write_rpc_count;
    stats->bytes_written = mgr->bytes_written;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

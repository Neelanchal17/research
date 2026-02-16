#!/usr/bin/env python3
"""Reference answer for Optimize Large File Transfer with Pipelining"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Find a file by path */
static file_entry_t* find_file(pipelined_file_transfer_t *pft, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (pft->files[i].in_use && strcmp(pft->files[i].path, path) == 0) {
            return &pft->files[i];
        }
    }
    return NULL;
}

/* Initialize the file transfer manager */
void pft_init(pipelined_file_transfer_t *pft, double network_latency_ms,
              double bandwidth_mbps, int pipeline_depth) {
    pft->network_latency_ms = network_latency_ms;
    pft->bandwidth_mbps = bandwidth_mbps;
    pft->pipeline_depth = pipeline_depth;
    pft->rpc_count = 0;
    pthread_mutex_init(&pft->rpc_lock, NULL);

    for (int i = 0; i < MAX_FILES; i++) {
        pft->files[i].in_use = false;
        pft->files[i].data = NULL;
    }
}

/* Create a file with given path and size */
void pft_create_file(pipelined_file_transfer_t *pft, const char *path, int size) {
    /* Find empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (!pft->files[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0 || size > MAX_FILE_SIZE) {
        return;
    }

    file_entry_t *f = &pft->files[slot];
    strncpy(f->path, path, MAX_PATH_LEN - 1);
    f->path[MAX_PATH_LEN - 1] = '\\0';
    f->data = (char *)malloc(size);
    if (f->data) {
        memset(f->data, 'x', size);
    }
    f->size = size;
    f->in_use = true;
}

/* Read a single chunk - simulates network latency */
int pft_read_chunk(pipelined_file_transfer_t *pft, const char *path,
                   int offset, int length, char *data_out) {
    /* Simulate network latency */
    usleep((useconds_t)(pft->network_latency_ms * 1000));

    pthread_mutex_lock(&pft->rpc_lock);
    pft->rpc_count++;
    pthread_mutex_unlock(&pft->rpc_lock);

    file_entry_t *f = find_file(pft, path);
    if (!f || !f->data) {
        return -1;
    }

    if (offset >= f->size) {
        return 0;
    }

    int bytes_to_read = length;
    if (offset + length > f->size) {
        bytes_to_read = f->size - offset;
    }

    memcpy(data_out, f->data + offset, bytes_to_read);

    /* Simulate transfer time based on bandwidth */
    double transfer_time_ms = (bytes_to_read * 8.0) / (pft->bandwidth_mbps * 1000.0);
    usleep((useconds_t)(transfer_time_ms * 1000));

    return bytes_to_read;
}

/* Thread function for pipelined chunk read */
static void* chunk_read_thread(void *arg) {
    chunk_read_args_t *args = (chunk_read_args_t *)arg;
    args->bytes_read = pft_read_chunk(args->pft, args->path,
                                       args->offset, args->length, args->data_out);
    return NULL;
}

/* Read entire file using pipelining */
int pft_read_file(pipelined_file_transfer_t *pft, const char *path,
                  int chunk_size, char *data_out) {
    file_entry_t *f = find_file(pft, path);
    if (!f || !f->data) {
        return -1;
    }

    int file_size = f->size;
    if (file_size == 0) {
        return 0;
    }

    /* Calculate number of chunks needed */
    int num_chunks = (file_size + chunk_size - 1) / chunk_size;
    if (num_chunks > MAX_CHUNKS) {
        num_chunks = MAX_CHUNKS;
    }

    /* Prepare chunk read arguments */
    chunk_read_args_t args[MAX_CHUNKS];
    pthread_t threads[MAX_CHUNKS];

    int offset = 0;
    for (int i = 0; i < num_chunks; i++) {
        args[i].pft = pft;
        args[i].path = path;
        args[i].offset = offset;
        args[i].length = (offset + chunk_size <= file_size) ? chunk_size : (file_size - offset);
        args[i].data_out = data_out + offset;
        args[i].bytes_read = 0;
        offset += args[i].length;
    }

    /* Launch threads in batches based on pipeline depth */
    int chunks_done = 0;
    while (chunks_done < num_chunks) {
        int batch_size = pft->pipeline_depth;
        if (chunks_done + batch_size > num_chunks) {
            batch_size = num_chunks - chunks_done;
        }

        /* Start batch of threads */
        for (int i = 0; i < batch_size; i++) {
            pthread_create(&threads[chunks_done + i], NULL,
                          chunk_read_thread, &args[chunks_done + i]);
        }

        /* Wait for batch to complete */
        for (int i = 0; i < batch_size; i++) {
            pthread_join(threads[chunks_done + i], NULL);
        }

        chunks_done += batch_size;
    }

    /* Calculate total bytes read */
    int total_bytes = 0;
    for (int i = 0; i < num_chunks; i++) {
        if (args[i].bytes_read > 0) {
            total_bytes += args[i].bytes_read;
        }
    }

    return total_bytes;
}

/* Get the total RPC count */
int pft_get_rpc_count(pipelined_file_transfer_t *pft) {
    return pft->rpc_count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

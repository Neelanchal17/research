#!/usr/bin/env python3
"""
Reference answer for: Async Checkpoint Manager
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static void* checkpoint_thread(void *arg) {
    AsyncCheckpointer *cp = (AsyncCheckpointer*)arg;
    while (cp->running) {
        pthread_mutex_lock(&cp->lock);
        for (int i = 0; i < cp->block_count; i++) {
            if (!cp->blocks[i].written) {
                cp->blocks[i].written = true;
                cp->blocks_checkpointed++;
            }
        }
        pthread_mutex_unlock(&cp->lock);
        struct timespec ts = {0, 1000000};  // 1ms
        nanosleep(&ts, NULL);
    }
    return NULL;
}

void async_cp_init(AsyncCheckpointer *cp, double fg_bw_ratio) {
    memset(cp, 0, sizeof(AsyncCheckpointer));
    cp->fg_bandwidth_ratio = fg_bw_ratio;
    pthread_mutex_init(&cp->lock, NULL);
}

void async_cp_add_pending(AsyncCheckpointer *cp, int block_id, const uint8_t *data) {
    pthread_mutex_lock(&cp->lock);
    if (cp->block_count < MAX_PENDING_BLOCKS) {
        PendingBlock *b = &cp->blocks[cp->block_count++];
        b->block_id = block_id;
        memcpy(b->data, data, BLOCK_SIZE);
        b->written = false;
    }
    pthread_mutex_unlock(&cp->lock);
}

void async_cp_start(AsyncCheckpointer *cp) {
    cp->running = true;
    pthread_create(&cp->thread, NULL, checkpoint_thread, cp);
}

void async_cp_stop(AsyncCheckpointer *cp) {
    cp->running = false;
    pthread_join(cp->thread, NULL);
}

void async_cp_destroy(AsyncCheckpointer *cp) {
    pthread_mutex_destroy(&cp->lock);
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

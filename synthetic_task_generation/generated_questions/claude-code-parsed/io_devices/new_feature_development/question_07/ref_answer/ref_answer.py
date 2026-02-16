#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 7: Add I/O Rate Limiting
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static struct client_limit* find_or_create_client(struct rate_limiter *rl, const char *client_id) {
    /* Find existing */
    for (int i = 0; i < rl->client_count; i++) {
        if (rl->clients[i].active && strcmp(rl->clients[i].client_id, client_id) == 0) {
            return &rl->clients[i];
        }
    }
    /* Create new */
    if (rl->client_count >= MAX_CLIENTS) return NULL;
    int idx = rl->client_count++;
    strncpy(rl->clients[idx].client_id, client_id, MAX_ID_LEN - 1);
    rl->clients[idx].client_id[MAX_ID_LEN - 1] = '\\0';
    rl->clients[idx].iops_limit = 0;
    rl->clients[idx].bandwidth_mbps = 0.0;
    rl->clients[idx].current_iops = 0;
    rl->clients[idx].current_bandwidth_mbps = 0.0;
    rl->clients[idx].window_start_us = 0;
    rl->clients[idx].total_bytes = 0;
    rl->clients[idx].total_ops = 0;
    rl->clients[idx].active = true;
    return &rl->clients[idx];
}

void limiter_init(struct rate_limiter *rl) {
    rl->client_count = 0;
    rl->current_time_us = 0;
    for (int i = 0; i < MAX_CLIENTS; i++) {
        rl->clients[i].active = false;
    }
}

void limiter_set_limit(struct rate_limiter *rl, const char *client_id,
                       int iops_limit, double bandwidth_mbps) {
    struct client_limit *c = find_or_create_client(rl, client_id);
    if (c) {
        c->iops_limit = iops_limit;
        c->bandwidth_mbps = bandwidth_mbps;
    }
}

uint64_t limiter_acquire(struct rate_limiter *rl, const char *client_id,
                         uint32_t size, uint64_t current_time_us) {
    struct client_limit *c = find_or_create_client(rl, client_id);
    if (!c) return 0;

    /* Reset window if needed (1 second window) */
    if (current_time_us - c->window_start_us >= 1000000) {
        c->current_iops = 0;
        c->current_bandwidth_mbps = 0.0;
        c->window_start_us = current_time_us;
    }

    uint64_t delay = 0;

    /* Check IOPS limit */
    if (c->iops_limit > 0 && c->current_iops >= c->iops_limit) {
        delay = 1000000 - (current_time_us - c->window_start_us);
    }

    /* Check bandwidth limit */
    if (c->bandwidth_mbps > 0.0) {
        double bytes_per_second = c->bandwidth_mbps * 1024 * 1024;
        double elapsed_seconds = (current_time_us - c->window_start_us) / 1000000.0;
        double allowed_bytes = bytes_per_second * elapsed_seconds;
        if (c->total_bytes >= allowed_bytes) {
            uint64_t bw_delay = 1000000 - (current_time_us - c->window_start_us);
            if (bw_delay > delay) delay = bw_delay;
        }
    }

    if (delay == 0) {
        c->current_iops++;
        c->total_ops++;
        c->total_bytes += size;
    }

    return delay;
}

void limiter_release(struct rate_limiter *rl, const char *client_id,
                     uint32_t size) {
    /* No-op in simple implementation */
}

void limiter_get_usage(struct rate_limiter *rl, const char *client_id,
                       int *out_iops, double *out_bandwidth_mbps) {
    struct client_limit *c = find_or_create_client(rl, client_id);
    if (c) {
        *out_iops = c->total_ops;
        *out_bandwidth_mbps = (double)c->total_bytes / 1024.0 / 1024.0;
    } else {
        *out_iops = 0;
        *out_bandwidth_mbps = 0.0;
    }
}

void limiter_reset_usage(struct rate_limiter *rl, const char *client_id) {
    struct client_limit *c = find_or_create_client(rl, client_id);
    if (c) {
        c->current_iops = 0;
        c->current_bandwidth_mbps = 0.0;
        c->total_bytes = 0;
        c->total_ops = 0;
        c->window_start_us = 0;
    }
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())

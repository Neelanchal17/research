#!/usr/bin/env python3
"""Reference answer for Reduce Callback Overhead with Bulk Callback Operations"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find a client by ID */
static client_info_t* find_client(callback_manager_t *mgr, const char *client_id) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->clients[i].in_use && strcmp(mgr->clients[i].client_id, client_id) == 0) {
            return &mgr->clients[i];
        }
    }
    return NULL;
}

/* Helper function to check if client has file cached */
static int client_has_file_cached(client_info_t *client, const char *path) {
    for (int i = 0; i < MAX_CACHED_FILES; i++) {
        if (client->cached_files[i].in_use &&
            strcmp(client->cached_files[i].path, path) == 0) {
            return 1;
        }
    }
    return 0;
}

/* Helper function to remove file from client cache */
static void remove_from_cache(client_info_t *client, const char *path) {
    for (int i = 0; i < MAX_CACHED_FILES; i++) {
        if (client->cached_files[i].in_use &&
            strcmp(client->cached_files[i].path, path) == 0) {
            client->cached_files[i].in_use = false;
            client->cached_count--;
            return;
        }
    }
}

/* Send batch callback to a client */
static void send_batch_callback(callback_manager_t *mgr, client_info_t *client) {
    if (client->pending_count == 0) {
        return;
    }

    /* Build array of path pointers for callback */
    const char *paths[MAX_PENDING_NOTIFICATIONS];
    int count = 0;

    for (int i = 0; i < MAX_PENDING_NOTIFICATIONS && count < client->pending_count; i++) {
        if (client->pending[i].in_use) {
            paths[count] = client->pending[i].path;
            count++;
        }
    }

    /* Call the handler if set */
    if (client->handler != NULL && count > 0) {
        client->handler(paths, count);
    }

    /* Update stats */
    mgr->callback_rpc_count++;
    mgr->total_notifications += count;

    /* Remove paths from client cache and clear pending */
    for (int i = 0; i < MAX_PENDING_NOTIFICATIONS; i++) {
        if (client->pending[i].in_use) {
            remove_from_cache(client, client->pending[i].path);
            client->pending[i].in_use = false;
        }
    }
    client->pending_count = 0;
}

/* Flush client if batch is full */
static void maybe_flush_client(callback_manager_t *mgr, client_info_t *client) {
    if (client->pending_count >= mgr->max_batch_size) {
        send_batch_callback(mgr, client);
    }
}

/* Queue a notification for batching */
static void queue_notification(callback_manager_t *mgr, client_info_t *client, const char *path) {
    /* Find empty slot in pending */
    for (int i = 0; i < MAX_PENDING_NOTIFICATIONS; i++) {
        if (!client->pending[i].in_use) {
            strncpy(client->pending[i].path, path, MAX_PATH_LEN - 1);
            client->pending[i].path[MAX_PATH_LEN - 1] = '\\0';
            client->pending[i].in_use = true;
            client->pending_count++;
            break;
        }
    }
    maybe_flush_client(mgr, client);
}

void callback_manager_init(callback_manager_t *mgr, float callback_latency_ms,
                           int max_batch_size, float batch_timeout_ms) {
    mgr->callback_latency_ms = callback_latency_ms;
    mgr->max_batch_size = max_batch_size;
    mgr->batch_timeout_ms = batch_timeout_ms;
    mgr->callback_rpc_count = 0;
    mgr->total_notifications = 0;
    mgr->client_count = 0;

    for (int i = 0; i < MAX_CLIENTS; i++) {
        mgr->clients[i].in_use = false;
        mgr->clients[i].cached_count = 0;
        mgr->clients[i].pending_count = 0;
        mgr->clients[i].handler = NULL;
        for (int j = 0; j < MAX_CACHED_FILES; j++) {
            mgr->clients[i].cached_files[j].in_use = false;
        }
        for (int j = 0; j < MAX_PENDING_NOTIFICATIONS; j++) {
            mgr->clients[i].pending[j].in_use = false;
        }
    }
}

int register_client(callback_manager_t *mgr, const char *client_id) {
    /* Check if client already exists */
    if (find_client(mgr, client_id) != NULL) {
        return 0;  /* Already registered */
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (!mgr->clients[i].in_use) {
            strncpy(mgr->clients[i].client_id, client_id, MAX_CLIENT_ID - 1);
            mgr->clients[i].client_id[MAX_CLIENT_ID - 1] = '\\0';
            mgr->clients[i].in_use = true;
            mgr->clients[i].cached_count = 0;
            mgr->clients[i].pending_count = 0;
            mgr->clients[i].handler = NULL;
            mgr->client_count++;
            return 0;
        }
    }
    return -1;  /* No space */
}

int client_caches_file(callback_manager_t *mgr, const char *client_id, const char *path) {
    client_info_t *client = find_client(mgr, client_id);
    if (client == NULL) {
        return -1;
    }

    /* Check if already cached */
    if (client_has_file_cached(client, path)) {
        return 0;
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_CACHED_FILES; i++) {
        if (!client->cached_files[i].in_use) {
            strncpy(client->cached_files[i].path, path, MAX_PATH_LEN - 1);
            client->cached_files[i].path[MAX_PATH_LEN - 1] = '\\0';
            client->cached_files[i].in_use = true;
            client->cached_count++;
            return 0;
        }
    }
    return -1;  /* No space */
}

void notify_file_modified(callback_manager_t *mgr, const char *path,
                          const char *modifier_client_id) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        client_info_t *client = &mgr->clients[i];
        if (client->in_use &&
            strcmp(client->client_id, modifier_client_id) != 0 &&
            client_has_file_cached(client, path)) {
            queue_notification(mgr, client, path);
        }
    }
}

void notify_files_modified(callback_manager_t *mgr, const char **paths, int paths_count,
                           const char *modifier_client_id) {
    for (int i = 0; i < paths_count; i++) {
        notify_file_modified(mgr, paths[i], modifier_client_id);
    }
    /* Flush all pending after batch */
    flush_pending(mgr);
}

void flush_pending(callback_manager_t *mgr) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->clients[i].in_use && mgr->clients[i].pending_count > 0) {
            send_batch_callback(mgr, &mgr->clients[i]);
        }
    }
}

int get_stats(callback_manager_t *mgr, int *callback_rpc_count) {
    if (callback_rpc_count != NULL) {
        *callback_rpc_count = mgr->callback_rpc_count;
    }
    return mgr->total_notifications;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

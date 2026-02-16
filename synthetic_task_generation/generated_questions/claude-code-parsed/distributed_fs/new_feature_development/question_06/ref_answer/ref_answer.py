#!/usr/bin/env python3
"""Reference answer for Directory Change Notifications Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find or create client queue */
static client_queue_t* find_or_create_client_queue(notification_manager_t *mgr, const char *client_id) {
    /* First, try to find existing queue */
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->client_queues[i].in_use &&
            strcmp(mgr->client_queues[i].client_id, client_id) == 0) {
            return &mgr->client_queues[i];
        }
    }
    /* Create new queue */
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (!mgr->client_queues[i].in_use) {
            client_queue_t *queue = &mgr->client_queues[i];
            strncpy(queue->client_id, client_id, MAX_CLIENT_ID - 1);
            queue->client_id[MAX_CLIENT_ID - 1] = '\\0';
            queue->head = 0;
            queue->tail = 0;
            queue->count = 0;
            queue->callback = NULL;
            queue->user_data = NULL;
            queue->in_use = true;
            return queue;
        }
    }
    return NULL;
}

/* Helper function to find client queue */
static client_queue_t* find_client_queue(notification_manager_t *mgr, const char *client_id) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (mgr->client_queues[i].in_use &&
            strcmp(mgr->client_queues[i].client_id, client_id) == 0) {
            return &mgr->client_queues[i];
        }
    }
    return NULL;
}

void notification_manager_init(notification_manager_t *mgr, int max_queued_events) {
    mgr->max_queued_events = max_queued_events;
    mgr->next_wd = 1;

    for (int i = 0; i < MAX_WATCHES; i++) {
        mgr->watches[i].in_use = false;
    }

    for (int i = 0; i < MAX_CLIENTS; i++) {
        mgr->client_queues[i].in_use = false;
    }
}

int add_watch(notification_manager_t *mgr, const char *client_id, uint32_t inode_num,
              uint32_t mask, bool recursive, watch_descriptor_t *wd_out) {
    /* Find an empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (!mgr->watches[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) {
        return 0;  /* No available slot - graceful degradation */
    }

    watch_descriptor_t *wd = &mgr->watches[slot];
    wd->wd = mgr->next_wd++;
    strncpy(wd->client_id, client_id, MAX_CLIENT_ID - 1);
    wd->client_id[MAX_CLIENT_ID - 1] = '\\0';
    wd->inode_num = inode_num;
    wd->mask = mask;
    wd->recursive = recursive;
    wd->in_use = true;

    /* Ensure client queue exists */
    find_or_create_client_queue(mgr, client_id);

    if (wd_out) {
        *wd_out = *wd;
    }

    return 0;
}

int remove_watch(notification_manager_t *mgr, int wd) {
    for (int i = 0; i < MAX_WATCHES; i++) {
        if (mgr->watches[i].in_use && mgr->watches[i].wd == wd) {
            mgr->watches[i].in_use = false;
            return 0;
        }
    }
    return -1;  /* Not found */
}

int get_watches_for_client(notification_manager_t *mgr, const char *client_id,
                            watch_descriptor_t watches[], int max_watches) {
    int count = 0;

    for (int i = 0; i < MAX_WATCHES && count < max_watches; i++) {
        if (mgr->watches[i].in_use &&
            strcmp(mgr->watches[i].client_id, client_id) == 0) {
            watches[count] = mgr->watches[i];
            count++;
        }
    }

    return count;
}

int generate_event(notification_manager_t *mgr, uint32_t inode_num,
                   uint32_t event_type, const char *name) {
    int count = 0;
    double timestamp = get_current_time();

    for (int i = 0; i < MAX_WATCHES; i++) {
        watch_descriptor_t *watch = &mgr->watches[i];
        if (!watch->in_use || watch->inode_num != inode_num) {
            continue;
        }

        /* Check if this watch cares about this event type */
        if (!(watch->mask & event_type)) {
            continue;
        }

        /* Find or create client queue */
        client_queue_t *queue = find_or_create_client_queue(mgr, watch->client_id);
        if (!queue) {
            continue;
        }

        /* Add event to queue if not full */
        if (queue->count < mgr->max_queued_events && queue->count < MAX_EVENTS_PER_CLIENT) {
            event_t *event = &queue->events[queue->tail];
            event->wd = watch->wd;
            event->mask = event_type;
            strncpy(event->name, name, MAX_NAME_LEN - 1);
            event->name[MAX_NAME_LEN - 1] = '\\0';
            event->inode_num = inode_num;
            event->timestamp = timestamp;
            event->in_use = true;

            queue->tail = (queue->tail + 1) % MAX_EVENTS_PER_CLIENT;
            queue->count++;

            /* Call callback if registered */
            if (queue->callback) {
                queue->callback(event, queue->user_data);
            }
        }

        count++;
    }

    return count;
}

int get_pending_events(notification_manager_t *mgr, const char *client_id,
                       event_t events[], int max_events) {
    client_queue_t *queue = find_client_queue(mgr, client_id);
    if (!queue) {
        return 0;
    }

    int count = 0;
    while (queue->count > 0 && count < max_events) {
        events[count] = queue->events[queue->head];
        queue->events[queue->head].in_use = false;
        queue->head = (queue->head + 1) % MAX_EVENTS_PER_CLIENT;
        queue->count--;
        count++;
    }

    return count;
}

int peek_pending_events(notification_manager_t *mgr, const char *client_id,
                        event_t events[], int max_events) {
    client_queue_t *queue = find_client_queue(mgr, client_id);
    if (!queue) {
        return 0;
    }

    int count = 0;
    int idx = queue->head;
    int remaining = queue->count;

    while (remaining > 0 && count < max_events) {
        events[count] = queue->events[idx];
        idx = (idx + 1) % MAX_EVENTS_PER_CLIENT;
        remaining--;
        count++;
    }

    return count;
}

int clear_events(notification_manager_t *mgr, const char *client_id) {
    client_queue_t *queue = find_client_queue(mgr, client_id);
    if (!queue) {
        return 0;
    }

    int count = queue->count;
    queue->head = 0;
    queue->tail = 0;
    queue->count = 0;

    return count;
}

int get_pending_event_count(notification_manager_t *mgr, const char *client_id) {
    client_queue_t *queue = find_client_queue(mgr, client_id);
    if (!queue) {
        return 0;
    }
    return queue->count;
}

int set_event_callback(notification_manager_t *mgr, const char *client_id,
                       void (*callback)(event_t *event, void *user_data), void *user_data) {
    client_queue_t *queue = find_or_create_client_queue(mgr, client_id);
    if (!queue) {
        return -1;
    }

    queue->callback = callback;
    queue->user_data = user_data;
    return 0;
}

int remove_client_watches(notification_manager_t *mgr, const char *client_id) {
    int removed = 0;

    for (int i = 0; i < MAX_WATCHES; i++) {
        if (mgr->watches[i].in_use &&
            strcmp(mgr->watches[i].client_id, client_id) == 0) {
            mgr->watches[i].in_use = false;
            removed++;
        }
    }

    return removed;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

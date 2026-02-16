#!/usr/bin/env python3
"""
Reference answer for: Write Coalescing for HDDs
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void coalescer_init(struct write_coalescer *wc, int max_buffer_size, double max_wait_ms) {
    wc->num_entries = 0;
    wc->max_buffer_size = max_buffer_size;
    wc->max_wait_ms = max_wait_ms;
    wc->writes_received = 0;
    wc->writes_coalesced = 0;
    for (int i = 0; i < MAX_BUFFER_SIZE; i++) {
        wc->buffer[i].valid = 0;
    }
}

static int has_write_to_track(struct write_coalescer *wc, int track) {
    for (int i = 0; i < wc->num_entries; i++) {
        if (wc->buffer[i].valid && wc->buffer[i].track == track) {
            return 1;
        }
    }
    return 0;
}

int coalescer_write(struct write_coalescer *wc, int track, int sector, uint8_t *data) {
    if (wc->num_entries >= wc->max_buffer_size) {
        return -1;
    }

    wc->writes_received++;

    /* Check if this is coalesced (same track already exists) */
    if (has_write_to_track(wc, track)) {
        wc->writes_coalesced++;
    }

    /* Find an empty slot or use next available */
    int idx = wc->num_entries;
    wc->buffer[idx].track = track;
    wc->buffer[idx].sector = sector;
    memcpy(wc->buffer[idx].data, data, BLOCK_SIZE);
    wc->buffer[idx].valid = 1;
    wc->num_entries++;

    return wc->writes_coalesced > 0 ? 1 : 0;
}

static int compare_entries(const void *a, const void *b) {
    const struct write_entry *ea = (const struct write_entry *)a;
    const struct write_entry *eb = (const struct write_entry *)b;

    /* Sort by track first */
    if (ea->track != eb->track) {
        return ea->track - eb->track;
    }
    /* Then by sector */
    return ea->sector - eb->sector;
}

int coalescer_flush(struct write_coalescer *wc, struct flush_result *results, int max_results) {
    if (wc->num_entries == 0) {
        return 0;
    }

    /* Sort the buffer by track and sector (SCAN order) */
    qsort(wc->buffer, wc->num_entries, sizeof(struct write_entry), compare_entries);

    int count = 0;
    for (int i = 0; i < wc->num_entries && count < max_results; i++) {
        if (wc->buffer[i].valid) {
            results[count].track = wc->buffer[i].track;
            results[count].sector = wc->buffer[i].sector;
            memcpy(results[count].data, wc->buffer[i].data, BLOCK_SIZE);
            count++;
        }
    }

    /* Clear the buffer */
    wc->num_entries = 0;
    for (int i = 0; i < MAX_BUFFER_SIZE; i++) {
        wc->buffer[i].valid = 0;
    }

    return count;
}

void coalescer_get_stats(struct write_coalescer *wc, struct coalesce_stats *stats) {
    stats->writes_received = wc->writes_received;
    stats->writes_coalesced = wc->writes_coalesced;
    if (wc->writes_received > 0) {
        stats->coalesce_ratio = (double)wc->writes_coalesced / wc->writes_received;
    } else {
        stats->coalesce_ratio = 0.0;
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

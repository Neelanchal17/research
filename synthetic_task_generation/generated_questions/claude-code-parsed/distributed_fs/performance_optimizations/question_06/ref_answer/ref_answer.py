#!/usr/bin/env python3
"""Reference answer for Write Coalescing Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Note: find_or_create_file, find_file, and disk_write are provided by the test harness */

/* Forward declaration */
int coalescer_sync(write_coalescer_t *wc);

/* Comparison function for sorting pending writes by offset */
static int compare_pending(const void *a, const void *b) {
    const pending_write_t *pa = (const pending_write_t *)a;
    const pending_write_t *pb = (const pending_write_t *)b;
    return pa->offset - pb->offset;
}

/* Helper: Flush pending writes for a single file */
static void flush_file(write_coalescer_t *wc, file_state_t *fs) {
    if (fs->pending_count == 0) return;

    /* Collect active pending writes into a temporary array for sorting */
    pending_write_t sorted[MAX_PENDING_WRITES];
    int count = 0;
    for (int i = 0; i < MAX_PENDING_WRITES; i++) {
        if (fs->pending[i].in_use) {
            sorted[count++] = fs->pending[i];
        }
    }

    if (count == 0) return;

    /* Sort by offset */
    qsort(sorted, count, sizeof(pending_write_t), compare_pending);

    /* Coalesce writes */
    uint8_t coalesced_data[MAX_FILE_SIZE];
    int coalesced_offset = sorted[0].offset;
    int coalesced_len = sorted[0].data_len;
    memcpy(coalesced_data, sorted[0].data, sorted[0].data_len);

    for (int i = 1; i < count; i++) {
        int current_end = coalesced_offset + coalesced_len;
        int next_offset = sorted[i].offset;
        int next_len = sorted[i].data_len;

        if (next_offset <= current_end + wc->max_gap) {
            /* Can coalesce */
            if (next_offset < current_end) {
                /* Overlapping - later write wins */
                int overlap_start = next_offset - coalesced_offset;
                for (int j = 0; j < next_len; j++) {
                    if (overlap_start + j < coalesced_len) {
                        coalesced_data[overlap_start + j] = sorted[i].data[j];
                    } else {
                        coalesced_data[coalesced_len++] = sorted[i].data[j];
                    }
                }
            } else {
                /* Gap within threshold - fill with zeros and extend */
                int gap = next_offset - current_end;
                if (gap > 0) {
                    memset(coalesced_data + coalesced_len, 0, gap);
                    coalesced_len += gap;
                }
                memcpy(coalesced_data + coalesced_len, sorted[i].data, next_len);
                coalesced_len += next_len;
            }
        } else {
            /* Gap too large - write current region and start new */
            disk_write(wc, fs, coalesced_offset, coalesced_data, coalesced_len);
            coalesced_offset = next_offset;
            coalesced_len = next_len;
            memcpy(coalesced_data, sorted[i].data, next_len);
        }
    }

    /* Write final coalesced region */
    disk_write(wc, fs, coalesced_offset, coalesced_data, coalesced_len);

    /* Clear pending writes and update pending_size */
    for (int i = 0; i < MAX_PENDING_WRITES; i++) {
        if (fs->pending[i].in_use) {
            wc->pending_size -= fs->pending[i].data_len;
            fs->pending[i].in_use = false;
        }
    }
    fs->pending_count = 0;
}

void coalescer_init(write_coalescer_t *wc, float disk_latency_ms,
                    int coalesce_threshold, int max_gap) {
    wc->disk_latency_ms = disk_latency_ms;
    wc->coalesce_threshold = coalesce_threshold;
    wc->max_gap = max_gap;
    wc->disk_write_count = 0;
    wc->bytes_written = 0;
    wc->pending_size = 0;

    for (int i = 0; i < MAX_FILES; i++) {
        wc->files[i].in_use = false;
        wc->files[i].pending_count = 0;
        wc->files[i].disk_data_len = 0;
    }
}

int coalescer_write(write_coalescer_t *wc, const char *path, int offset,
                    const uint8_t *data, int data_len) {
    if (data_len > 256) return -1;  /* Exceeds max per-write size */

    file_state_t *fs = find_or_create_file(wc, path);
    if (!fs) return -1;

    /* Find an empty pending slot */
    int slot = -1;
    for (int i = 0; i < MAX_PENDING_WRITES; i++) {
        if (!fs->pending[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) return -1;  /* No space for pending write */

    pending_write_t *pw = &fs->pending[slot];
    pw->offset = offset;
    pw->data_len = data_len;
    memcpy(pw->data, data, data_len);
    pw->in_use = true;
    fs->pending_count++;
    wc->pending_size += data_len;

    /* Trigger sync if threshold exceeded */
    if (wc->pending_size >= wc->coalesce_threshold) {
        coalescer_sync(wc);
    }

    return 0;
}

int coalescer_sync(write_coalescer_t *wc) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (wc->files[i].in_use) {
            flush_file(wc, &wc->files[i]);
        }
    }
    return 0;
}

int coalescer_read(write_coalescer_t *wc, const char *path, int offset,
                   int length, uint8_t *out_data) {
    file_state_t *fs = find_file(wc, path);

    /* Build result starting from disk data */
    uint8_t result[MAX_FILE_SIZE];
    int result_len = 0;

    if (fs) {
        memcpy(result, fs->disk_data, fs->disk_data_len);
        result_len = fs->disk_data_len;

        /* Apply pending writes (in order they were added, so later wins) */
        for (int i = 0; i < MAX_PENDING_WRITES; i++) {
            if (fs->pending[i].in_use) {
                pending_write_t *pw = &fs->pending[i];
                int end = pw->offset + pw->data_len;
                if (end > result_len) {
                    memset(result + result_len, 0, end - result_len);
                    result_len = end;
                }
                memcpy(result + pw->offset, pw->data, pw->data_len);
            }
        }
    }

    /* Extract requested range */
    int available = result_len - offset;
    if (available < 0) available = 0;
    int to_copy = (length < available) ? length : available;

    if (to_copy > 0) {
        memcpy(out_data, result + offset, to_copy);
    }

    return to_copy;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())

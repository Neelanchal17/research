#!/usr/bin/env python3
"""
Reference answer for: Disk Queue Visualization
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int count_pending_requests(DiskQueueVisualizer *viz) {
    int count = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        if (viz->pending[i].active) {
            count++;
        }
    }
    return count;
}

static void record_queue_depth(DiskQueueVisualizer *viz) {
    if (viz->history_count < MAX_HISTORY) {
        viz->queue_depth_history[viz->history_count++] = count_pending_requests(viz);
    }
}

void viz_init(DiskQueueVisualizer *viz, int num_tracks) {
    memset(viz, 0, sizeof(DiskQueueVisualizer));
    viz->num_tracks = num_tracks;
    viz->head_position = 0;
    viz->seek_direction = 1;
}

void viz_update_head_position(DiskQueueVisualizer *viz, int track) {
    if (track > viz->head_position) {
        viz->seek_direction = 1;
    } else if (track < viz->head_position) {
        viz->seek_direction = -1;
    }
    viz->head_position = track;
}

void viz_add_pending_request(DiskQueueVisualizer *viz, int request_id, int track) {
    for (int i = 0; i < MAX_PENDING; i++) {
        if (!viz->pending[i].active) {
            viz->pending[i].request_id = request_id;
            viz->pending[i].track = track;
            viz->pending[i].active = true;
            if (track >= 0 && track < 10000) {
                viz->track_access_counts[track]++;
            }
            record_queue_depth(viz);
            return;
        }
    }
}

void viz_remove_pending_request(DiskQueueVisualizer *viz, int request_id) {
    for (int i = 0; i < MAX_PENDING; i++) {
        if (viz->pending[i].active && viz->pending[i].request_id == request_id) {
            viz->pending[i].active = false;
            record_queue_depth(viz);
            return;
        }
    }
}

int viz_render_text(DiskQueueVisualizer *viz, char *buffer, int buffer_size) {
    int pos = 0;
    int pending_count = count_pending_requests(viz);

    /* Header */
    pos += snprintf(buffer + pos, buffer_size - pos,
                    "Disk Queue Visualization (tracks: 0-%d)\\n", viz->num_tracks);
    if (pos >= buffer_size) return pos;

    /* Separator */
    for (int i = 0; i < VIZ_WIDTH && pos < buffer_size - 1; i++) {
        buffer[pos++] = '=';
    }
    buffer[pos++] = '\\n';

    /* Scale factor */
    float scale = (float)(VIZ_WIDTH - 10) / (float)viz->num_tracks;
    if (viz->num_tracks == 0) scale = 1.0f;

    /* Create track line */
    char track_line[VIZ_WIDTH];
    for (int i = 0; i < VIZ_WIDTH - 10; i++) {
        track_line[i] = '-';
    }
    track_line[VIZ_WIDTH - 10] = '\\0';

    /* Mark pending requests */
    for (int i = 0; i < MAX_PENDING; i++) {
        if (viz->pending[i].active) {
            int line_pos = (int)(viz->pending[i].track * scale);
            if (line_pos >= 0 && line_pos < VIZ_WIDTH - 10) {
                track_line[line_pos] = '*';
            }
        }
    }

    /* Mark head position */
    int head_pos = (int)(viz->head_position * scale);
    if (head_pos >= 0 && head_pos < VIZ_WIDTH - 10) {
        track_line[head_pos] = '|';
    }

    pos += snprintf(buffer + pos, buffer_size - pos, "[%5d] %s\\n",
                    viz->head_position, track_line);

    /* Direction and stats */
    const char *direction = viz->seek_direction > 0 ? "->" : "<-";
    pos += snprintf(buffer + pos, buffer_size - pos, "Direction: %s\\n", direction);
    pos += snprintf(buffer + pos, buffer_size - pos, "Pending requests: %d\\n", pending_count);
    pos += snprintf(buffer + pos, buffer_size - pos, "Head at track: %d\\n", viz->head_position);

    return pos;
}

int viz_render_heatmap(DiskQueueVisualizer *viz, char *buffer, int buffer_size, int num_buckets) {
    if (num_buckets <= 0) return 0;

    int pos = 0;
    int bucket_size = viz->num_tracks / num_buckets;
    if (bucket_size == 0) bucket_size = 1;

    pos += snprintf(buffer + pos, buffer_size - pos, "Access Heatmap:\\n");

    for (int i = 0; i < num_buckets && pos < buffer_size - 20; i++) {
        int start_track = i * bucket_size;
        int end_track = (i + 1) * bucket_size;
        if (end_track > viz->num_tracks) end_track = viz->num_tracks;

        int count = 0;
        for (int t = start_track; t < end_track && t < 10000; t++) {
            count += viz->track_access_counts[t];
        }

        pos += snprintf(buffer + pos, buffer_size - pos,
                        "[%5d-%5d]: %d\\n", start_track, end_track - 1, count);
    }

    return pos;
}

int viz_get_queue_depth_history(DiskQueueVisualizer *viz, int *out, int max_count) {
    int count = viz->history_count;
    if (count > max_count) count = max_count;

    for (int i = 0; i < count; i++) {
        out[i] = viz->queue_depth_history[i];
    }

    return count;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())

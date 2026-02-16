#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 8: Predictive Pre-allocation

Answer Derivation:
Predictive pre-allocation uses multi-signal prediction with confidence scoring.
The implementation tracks file size statistics by extension, builds confidence
over time, and pre-allocates contiguous blocks when confidence is high enough.
Unused blocks are reclaimed on file close, and continuous model updates improve
accuracy over time.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
/* Helper to extract file extension */
static const char* get_extension(const char *filename) {
    const char *dot = NULL;
    while (*filename) {
        if (*filename == '.') dot = filename + 1;
        filename++;
    }
    return dot ? dot : "";
}

/* Hash function for extension */
static unsigned int ext_hash(const char *ext) {
    unsigned int hash = 0;
    while (*ext) {
        hash = hash * 31 + (unsigned char)*ext++;
    }
    return hash % 256;
}

u64 ext4_predict_file_size(struct ext4_predictive_alloc *pa,
                           const char *filename, u32 parent_dir) {
    if (!pa || !filename) return 0;

    const char *ext = get_extension(filename);
    if (!ext || !*ext) return 0;

    unsigned int hash = ext_hash(ext);
    struct ext4_size_prediction *model = &pa->ext_models[hash];

    /* Need sufficient samples and confidence */
    if (model->sample_count < 10 || model->confidence < EXT4_PREALLOC_CONFIDENCE_THRESHOLD) {
        return 0;
    }

    return model->mean_size;
}

int ext4_prealloc_on_create(struct ext4_predictive_alloc *pa,
                            u32 inode, const char *filename, u32 parent_dir) {
    if (!pa || !filename || !pa->pending) return 0;

    u64 predicted_size = ext4_predict_file_size(pa, filename, parent_dir);
    if (predicted_size == 0) return 0;

    /* Calculate blocks needed */
    u32 blocks_needed = (predicted_size + EXT4_BLOCK_SIZE - 1) / EXT4_BLOCK_SIZE;
    if (blocks_needed > pa->max_prealloc_blocks) {
        blocks_needed = pa->max_prealloc_blocks;
    }

    /* Find slot in pending array */
    if (pa->pending_count >= EXT4_MAX_PENDING) return -1;

    struct ext4_pending_prealloc *pending = &pa->pending[pa->pending_count];
    pending->inode = inode;
    pending->blocks = (u32 *)malloc(blocks_needed * sizeof(u32));
    if (!pending->blocks) return -1;

    /* Simulate block allocation */
    for (u32 i = 0; i < blocks_needed; i++) {
        pending->blocks[i] = inode * 1000 + i;  /* Simulated block numbers */
    }
    pending->block_count = blocks_needed;
    pending->predicted_size = predicted_size;
    pending->actual_written = 0;

    pa->pending_count++;
    return (int)blocks_needed;
}

void ext4_prealloc_on_close(struct ext4_predictive_alloc *pa, u32 inode) {
    if (!pa || !pa->pending) return;

    /* Find the pending preallocation for this inode */
    for (u32 i = 0; i < pa->pending_count; i++) {
        if (pa->pending[i].inode == inode) {
            /* Free unused blocks */
            if (pa->pending[i].blocks) {
                free(pa->pending[i].blocks);
                pa->pending[i].blocks = NULL;
            }
            /* Mark as closed by setting inode to 0 */
            pa->pending[i].inode = 0;
            return;
        }
    }
}

void ext4_update_prediction_model(struct ext4_predictive_alloc *pa,
                                  const char *filename, u64 actual_size) {
    if (!pa || !filename) return;

    const char *ext = get_extension(filename);
    if (!ext || !*ext) return;

    unsigned int hash = ext_hash(ext);
    struct ext4_size_prediction *model = &pa->ext_models[hash];

    /* Update running average */
    if (model->sample_count == 0) {
        model->mean_size = actual_size;
        model->std_dev = 0;
    } else {
        /* Incremental mean update */
        u64 old_mean = model->mean_size;
        model->mean_size = (old_mean * model->sample_count + actual_size) / (model->sample_count + 1);

        /* Update standard deviation estimate */
        u64 diff = (actual_size > old_mean) ? (actual_size - old_mean) : (old_mean - actual_size);
        model->std_dev = (model->std_dev * model->sample_count + diff) / (model->sample_count + 1);
    }

    model->sample_count++;

    /* Update confidence based on sample count and variance */
    /* Scale: 10+ samples with low variance = high confidence */
    u32 count_factor = 0;
    if (model->sample_count >= 10) {
        count_factor = 70;  /* Base confidence of 70 when we have 10+ samples */
        if (model->sample_count >= 20) count_factor = 85;
        if (model->sample_count >= 50) count_factor = 95;
        if (model->sample_count >= 100) count_factor = 100;
    } else {
        count_factor = (model->sample_count * 7);  /* 0-63 for 0-9 samples */
    }

    /* Reduce confidence if variance is high */
    u32 variance_penalty = 0;
    if (model->mean_size > 0 && model->std_dev > 0) {
        u64 cv = (model->std_dev * 100) / model->mean_size;
        if (cv > 50) variance_penalty = 30;
        else if (cv > 25) variance_penalty = 15;
    }

    model->confidence = (u8)((count_factor > variance_penalty) ? (count_factor - variance_penalty) : 0);
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

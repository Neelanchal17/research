#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 2: Self-Healing Storage

Answer Derivation:
    This question tests understanding of self-healing storage systems.
    Key aspects:
    1. Automatic corruption detection and repair workflow
    2. Replica management for redundancy
    3. Error escalation for unrecoverable errors
    4. Audit logging of repairs
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
/*
 * healing_read - Read with automatic corruption repair
 * @ctx: self-healing context
 * @block_id: block to read
 * @buffer: output buffer
 * @len: buffer length
 *
 * Returns 0 on success (possibly after repair), -5 (EIO) if unrecoverable
 */
int healing_read(struct self_healing_ctx *ctx,
                 uint64_t block_id, void *buffer, size_t len)
{
    uint32_t stored_cs, computed_cs;
    int i, ret;

    /* Try primary first */
    ret = read_block_with_checksum(ctx->primary, block_id, buffer, len,
                                    &stored_cs);
    if (ret == 0) {
        computed_cs = crc32(0, buffer, len);
        if (computed_cs == stored_cs)
            return 0;  /* Primary is good */
    }

    /* Primary corrupted or read failed - try replicas */
    for (i = 0; i < ctx->num_replicas; i++) {
        ret = read_block_with_checksum(ctx->replicas[i], block_id,
                                        buffer, len, &stored_cs);
        if (ret != 0)
            continue;

        computed_cs = crc32(0, buffer, len);
        if (computed_cs == stored_cs) {
            /* Found good copy - repair primary */
            ret = repair_primary(ctx, block_id, buffer, len);
            log_heal_event(ctx, block_id,
                           ret == 0 ? HEAL_SUCCESS : HEAL_WRITE_FAILED, i);
            return ret == 0 ? 0 : -5;  /* -EIO */
        }
    }

    /* All copies corrupted */
    log_heal_event(ctx, block_id, HEAL_ALL_CORRUPTED, -1);
    ctx->fail_count++;

    return -5;  /* -EIO */
}

void log_heal_event(struct self_healing_ctx *ctx,
                    uint64_t block_id, enum heal_result result,
                    int source_replica)
{
    struct heal_log_entry *entry;

    entry = (struct heal_log_entry *)malloc(sizeof(*entry));
    if (!entry)
        return;

    entry->block_id = block_id;
    entry->timestamp_jiffies = jiffies;
    entry->result = result;
    entry->source_replica = source_replica;
    entry->next = NULL;

    /* Add to tail of list */
    if (ctx->heal_log_tail) {
        ctx->heal_log_tail->next = entry;
        ctx->heal_log_tail = entry;
    } else {
        ctx->heal_log_head = entry;
        ctx->heal_log_tail = entry;
    }

    if (result == HEAL_SUCCESS)
        ctx->heal_count++;
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

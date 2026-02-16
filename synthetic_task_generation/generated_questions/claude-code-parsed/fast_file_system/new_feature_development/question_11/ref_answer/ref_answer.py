#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 11: Hot/Cold Data Separation

Answer Derivation:
Hot/cold separation tracks access patterns to classify data temperature.
Migration moves data between tiers. Periodic decay ensures cold data is
eventually migrated.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return '''
/*
 * ext4_record_access - Record an access event and update temperature tracking
 * @ta: tiered allocation structure
 * @inode: inode number being accessed
 * @block: block number being accessed
 * @is_write: 1 for write access, 0 for read access
 *
 * Updates both file-level and block-level temperature information.
 * Write accesses count more heavily toward temperature calculation.
 */
void ext4_record_access(struct ext4_tiered_alloc *ta, u32 inode,
                        u32 block, u8 is_write)
{
    struct ext4_temp_info *file_ti;
    struct ext4_temp_info *block_ti;

    /* Validate inode and block bounds */
    if (inode >= ta->tracker.file_count || block >= ta->tracker.block_count)
        return;

    file_ti = &ta->tracker.file_temps[inode];
    block_ti = &ta->tracker.block_temps[block];

    /* Update file temperature info */
    /* Writes count as 2 accesses, reads count as 1 */
    file_ti->access_count += is_write ? 2 : 1;
    file_ti->last_access = g_current_jiffies;

    /* Update block temperature info */
    block_ti->access_count += is_write ? 2 : 1;
    block_ti->last_access = g_current_jiffies;

    /* Recalculate temperatures */
    file_ti->temperature = ext4_calculate_temperature(file_ti);
    block_ti->temperature = ext4_calculate_temperature(block_ti);
}

/*
 * ext4_calculate_temperature - Calculate temperature from access pattern
 * @ti: temperature info structure
 *
 * Returns: temperature level (HOT, WARM, COLD, or FROZEN)
 *
 * Temperature is calculated based on:
 * - Recency: How recently was the data accessed
 * - Frequency: How often has the data been accessed
 */
u8 ext4_calculate_temperature(struct ext4_temp_info *ti)
{
    u64 time_since_access;
    double recency_score;
    double frequency_score;
    double combined_score;

    /* Handle case with no accesses */
    if (ti->access_count == 0)
        return EXT4_TEMP_COLD;

    /* Calculate time since last access */
    time_since_access = g_current_jiffies - ti->last_access;

    /* Calculate recency score (decays over time) */
    /* Using decay interval as the reference time unit */
    recency_score = 1.0 / (1.0 + (double)time_since_access / EXT4_TEMP_DECAY_INTERVAL);

    /* Calculate frequency score (logarithmic scale) */
    /* Cap at 100 accesses for full score */
    frequency_score = (double)ti->access_count / 100.0;
    if (frequency_score > 1.0)
        frequency_score = 1.0;

    /* Combined score: 60% recency, 40% frequency */
    combined_score = (recency_score * 0.6) + (frequency_score * 0.4);

    /* Map score to temperature level */
    if (combined_score > 0.7)
        return EXT4_TEMP_HOT;
    else if (combined_score > 0.4)
        return EXT4_TEMP_WARM;
    else if (combined_score > 0.1)
        return EXT4_TEMP_COLD;
    else
        return EXT4_TEMP_FROZEN;
}

/*
 * ext4_allocate_tiered - Allocate blocks in the appropriate tier
 * @ta: tiered allocation structure
 * @inode: inode number requesting allocation
 * @num_blocks: number of blocks to allocate
 *
 * Returns: starting block group number on success, -1 on failure
 *
 * Allocates blocks in a block group appropriate for the inode's
 * current temperature level.
 */
int ext4_allocate_tiered(struct ext4_tiered_alloc *ta, u32 inode,
                         u32 num_blocks)
{
    u8 temp;
    u32 *groups;
    u32 group_count;
    u32 selected_group;

    /* Validate inode */
    if (inode >= ta->tracker.file_count)
        return -1;

    /* Get the current temperature for this inode */
    temp = ta->tracker.file_temps[inode].temperature;

    /* Select appropriate tier based on temperature */
    switch (temp) {
    case EXT4_TEMP_HOT:
        groups = ta->hot_groups;
        group_count = ta->hot_group_count;
        break;
    case EXT4_TEMP_WARM:
        groups = ta->warm_groups;
        group_count = ta->warm_group_count;
        break;
    case EXT4_TEMP_COLD:
    case EXT4_TEMP_FROZEN:
    default:
        groups = ta->cold_groups;
        group_count = ta->cold_group_count;
        break;
    }

    /* Ensure we have groups available */
    if (group_count == 0 || groups == NULL)
        return -1;

    /* Simple allocation: use first available group in tier */
    /* In a real implementation, this would check free space */
    selected_group = groups[0];

    return (int)selected_group;
}

/*
 * ext4_migrate_data - Migrate inode data to a target tier
 * @ta: tiered allocation structure
 * @inode: inode to migrate
 * @target_tier: target temperature tier
 *
 * Returns: 0 on success, -1 on failure
 *
 * Migrates an inode's data blocks to block groups in the target tier.
 * Updates the inode's temperature to reflect the new tier.
 */
int ext4_migrate_data(struct ext4_tiered_alloc *ta, u32 inode, u8 target_tier)
{
    u32 *target_groups;
    u32 target_group_count;

    /* Validate inode */
    if (inode >= ta->tracker.file_count)
        return -1;

    /* Validate target tier */
    if (target_tier > EXT4_TEMP_HOT)
        return -1;

    /* Select target tier groups */
    switch (target_tier) {
    case EXT4_TEMP_HOT:
        target_groups = ta->hot_groups;
        target_group_count = ta->hot_group_count;
        break;
    case EXT4_TEMP_WARM:
        target_groups = ta->warm_groups;
        target_group_count = ta->warm_group_count;
        break;
    case EXT4_TEMP_COLD:
    case EXT4_TEMP_FROZEN:
    default:
        target_groups = ta->cold_groups;
        target_group_count = ta->cold_group_count;
        break;
    }

    /* Ensure target tier has groups */
    if (target_group_count == 0 || target_groups == NULL)
        return -1;

    /*
     * In a real implementation, this would:
     * 1. Lock the inode
     * 2. Allocate new blocks in target tier
     * 3. Copy data from old blocks to new blocks
     * 4. Update extent tree to point to new blocks
     * 5. Free old blocks
     * 6. Unlock the inode
     *
     * For this simulation, we just update the temperature.
     */

    /* Update the inode's temperature to the target tier */
    ta->tracker.file_temps[inode].temperature = target_tier;

    return 0;
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

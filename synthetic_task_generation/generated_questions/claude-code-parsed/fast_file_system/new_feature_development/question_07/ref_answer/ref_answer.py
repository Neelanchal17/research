#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 7: Hierarchical Block Groups

Answer Derivation:
Hierarchical block groups enable large-scale filesystem management with region-level
policies and quotas. The implementation organizes block groups into zones (64 BGs each)
and zones into regions (16 zones each), enabling efficient top-down allocation that
respects hierarchy constraints while maintaining locality.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
void ext4_hier_init(struct ext4_hierarchical_bg *hbg, u32 total_groups) {
    hbg->total_bgs = total_groups;

    /* Calculate number of zones and regions needed */
    u32 zone_count = (total_groups + EXT4_BGS_PER_ZONE - 1) / EXT4_BGS_PER_ZONE;
    u32 region_count = (zone_count + EXT4_ZONES_PER_REGION - 1) / EXT4_ZONES_PER_REGION;

    hbg->zone_count = zone_count;
    hbg->region_count = region_count;

    /* Allocate regions */
    hbg->regions = (struct ext4_region *)calloc(region_count, sizeof(struct ext4_region));
    for (u32 i = 0; i < region_count; i++) {
        hbg->regions[i].region_id = i;
        hbg->regions[i].free_clusters = 0;
        hbg->regions[i].zone_count = 0;
        hbg->regions[i].policy_flags = 0;
    }

    /* Allocate zones */
    hbg->zones = (struct ext4_zone *)calloc(zone_count, sizeof(struct ext4_zone));
    for (u32 i = 0; i < zone_count; i++) {
        hbg->zones[i].zone_id = i;
        hbg->zones[i].region_id = i / EXT4_ZONES_PER_REGION;
        hbg->zones[i].free_clusters = 0;
        hbg->zones[i].bg_count = EXT4_BGS_PER_ZONE;
        hbg->regions[hbg->zones[i].region_id].zone_count++;
    }

    /* Allocate mapping arrays */
    hbg->zone_to_region = (u32 *)calloc(zone_count, sizeof(u32));
    for (u32 i = 0; i < zone_count; i++) {
        hbg->zone_to_region[i] = i / EXT4_ZONES_PER_REGION;
    }

    hbg->bg_to_zone = (u32 *)calloc(total_groups, sizeof(u32));
    for (u32 i = 0; i < total_groups; i++) {
        hbg->bg_to_zone[i] = i / EXT4_BGS_PER_ZONE;
    }
}

void ext4_get_hierarchy_path(struct ext4_hierarchical_bg *hbg, u32 bg,
                             u32 *region, u32 *zone) {
    if (bg >= hbg->total_bgs) {
        *region = 0;
        *zone = 0;
        return;
    }

    *zone = hbg->bg_to_zone[bg];
    *region = hbg->zone_to_region[*zone];
}

u32 ext4_find_allocation_target(struct ext4_hierarchical_bg *hbg,
                                 u32 parent_inode_bg, u64 size_hint) {
    u32 parent_zone, parent_region;
    ext4_get_hierarchy_path(hbg, parent_inode_bg, &parent_region, &parent_zone);

    /* First try same zone as parent for locality */
    if (hbg->zones[parent_zone].free_clusters >= size_hint) {
        /* Return first BG in zone */
        return parent_zone * EXT4_BGS_PER_ZONE;
    }

    /* Try other zones in same region */
    u32 region_start_zone = parent_region * EXT4_ZONES_PER_REGION;
    u32 region_end_zone = region_start_zone + EXT4_ZONES_PER_REGION;
    if (region_end_zone > hbg->zone_count) region_end_zone = hbg->zone_count;

    for (u32 z = region_start_zone; z < region_end_zone; z++) {
        if (hbg->zones[z].free_clusters >= size_hint) {
            return z * EXT4_BGS_PER_ZONE;
        }
    }

    /* Fall back to any zone with sufficient space */
    for (u32 z = 0; z < hbg->zone_count; z++) {
        if (hbg->zones[z].free_clusters >= size_hint) {
            return z * EXT4_BGS_PER_ZONE;
        }
    }

    /* No space found, return parent BG as fallback */
    return parent_inode_bg;
}

void ext4_update_hierarchy_stats(struct ext4_hierarchical_bg *hbg,
                                  u32 bg, s64 cluster_delta) {
    u32 zone, region;
    ext4_get_hierarchy_path(hbg, bg, &region, &zone);

    /* Update zone free cluster count */
    hbg->zones[zone].free_clusters += cluster_delta;

    /* Update region free cluster count */
    hbg->regions[region].free_clusters += cluster_delta;
}

void ext4_hier_free(struct ext4_hierarchical_bg *hbg) {
    if (hbg->regions) free(hbg->regions);
    if (hbg->zones) free(hbg->zones);
    if (hbg->zone_to_region) free(hbg->zone_to_region);
    if (hbg->bg_to_zone) free(hbg->bg_to_zone);
    hbg->regions = NULL;
    hbg->zones = NULL;
    hbg->zone_to_region = NULL;
    hbg->bg_to_zone = NULL;
}
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())

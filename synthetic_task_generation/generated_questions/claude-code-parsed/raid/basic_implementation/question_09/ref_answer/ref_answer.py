#!/usr/bin/env python3
"""
Reference answer for: RAID Capacity Calculator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
int raid_get_min_disks(RAIDLevel level) {
    switch (level) {
        case RAID_0: return 1;
        case RAID_1: return 2;
        case RAID_4: return 3;
        case RAID_5: return 3;
        case RAID_6: return 4;
        case RAID_10: return 4;
        default: return -1;
    }
}

const char* raid_level_name(RAIDLevel level) {
    switch (level) {
        case RAID_0: return "RAID-0";
        case RAID_1: return "RAID-1";
        case RAID_4: return "RAID-4";
        case RAID_5: return "RAID-5";
        case RAID_6: return "RAID-6";
        case RAID_10: return "RAID-10";
        default: return "Unknown";
    }
}

bool raid_validate_config(RAIDConfig *config) {
    int min_disks = raid_get_min_disks(config->level);
    if (config->num_disks < min_disks) return false;

    if (config->level == RAID_10 && config->num_disks % 2 != 0) {
        return false;
    }

    return true;
}

RAIDCapacityResult raid_calculate_capacity(RAIDConfig *config) {
    RAIDCapacityResult result = {0};

    result.min_disks_required = raid_get_min_disks(config->level);
    result.raw_capacity = (uint64_t)config->num_disks * config->disk_size_bytes;

    if (!raid_validate_config(config)) {
        result.valid_config = false;
        result.error_msg = "Invalid configuration";
        return result;
    }

    result.valid_config = true;

    switch (config->level) {
        case RAID_0:
            result.usable_capacity = result.raw_capacity;
            result.fault_tolerance = 0;
            break;

        case RAID_1:
            result.usable_capacity = config->disk_size_bytes;
            result.fault_tolerance = config->num_disks - 1;
            break;

        case RAID_4:
        case RAID_5:
            result.usable_capacity = (uint64_t)(config->num_disks - 1) *
                                     config->disk_size_bytes;
            result.fault_tolerance = 1;
            break;

        case RAID_6:
            result.usable_capacity = (uint64_t)(config->num_disks - 2) *
                                     config->disk_size_bytes;
            result.fault_tolerance = 2;
            break;

        case RAID_10:
            result.usable_capacity = (uint64_t)(config->num_disks / 2) *
                                     config->disk_size_bytes;
            result.fault_tolerance = 1;  /* Guaranteed, could be more */
            break;
    }

    result.efficiency = (double)result.usable_capacity / result.raw_capacity;
    return result;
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

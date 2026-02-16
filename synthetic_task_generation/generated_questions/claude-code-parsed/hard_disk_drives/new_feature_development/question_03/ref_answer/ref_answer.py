#!/usr/bin/env python3
"""
Reference answer for: Add Disk Power Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void power_init(DiskPowerManager *pm, float idle_timeout_ms, float standby_timeout_ms) {
    pm->state = POWER_STATE_ACTIVE;
    pm->idle_timeout_ms = idle_timeout_ms;
    pm->standby_timeout_ms = standby_timeout_ms;
    pm->last_io_time = 0;
    pm->current_time = 0;
    pm->idle_entered_time = 0;
    pm->active_time_ms = 0;
    pm->idle_time_ms = 0;
    pm->standby_time_ms = 0;
    pm->spinups = 0;
    pm->spinup_delay_count = 0;
    pm->spinup_delay_base = 5000.0;  /* 5 seconds spinup time */
}

float power_on_io_start(DiskPowerManager *pm) {
    float delay = 0.0;

    if (pm->state == POWER_STATE_STANDBY) {
        delay = pm->spinup_delay_base;
        pm->spinups++;
        if (pm->spinup_delay_count < 1000) {
            pm->spinup_delays[pm->spinup_delay_count++] = delay;
        }
    }

    pm->state = POWER_STATE_ACTIVE;
    return delay;
}

void power_on_io_complete(DiskPowerManager *pm) {
    pm->last_io_time = pm->current_time;
}

int power_update(DiskPowerManager *pm, float current_time_ms) {
    int prev_state = pm->state;
    float elapsed = current_time_ms - pm->current_time;
    pm->current_time = current_time_ms;

    /* Update time tracking */
    if (prev_state == POWER_STATE_ACTIVE) {
        pm->active_time_ms += elapsed;
    } else if (prev_state == POWER_STATE_IDLE) {
        pm->idle_time_ms += elapsed;
    } else if (prev_state == POWER_STATE_STANDBY) {
        pm->standby_time_ms += elapsed;
    }

    /* Check state transitions */
    float time_since_io = current_time_ms - pm->last_io_time;

    if (pm->state == POWER_STATE_ACTIVE) {
        if (time_since_io >= pm->idle_timeout_ms) {
            pm->state = POWER_STATE_IDLE;
            pm->idle_entered_time = current_time_ms;
        }
    } else if (pm->state == POWER_STATE_IDLE) {
        float time_in_idle = current_time_ms - pm->idle_entered_time;
        if (time_in_idle >= pm->standby_timeout_ms) {
            pm->state = POWER_STATE_STANDBY;
        }
    }

    return (pm->state != prev_state) ? pm->state : -1;
}

const char* power_get_current_state(DiskPowerManager *pm) {
    switch (pm->state) {
        case POWER_STATE_ACTIVE: return "active";
        case POWER_STATE_IDLE: return "idle";
        case POWER_STATE_STANDBY: return "standby";
        default: return "unknown";
    }
}

PowerStats power_get_stats(DiskPowerManager *pm) {
    PowerStats stats = {0};

    stats.active_time_ms = pm->active_time_ms;
    stats.idle_time_ms = pm->idle_time_ms;
    stats.standby_time_ms = pm->standby_time_ms;
    stats.spinups = pm->spinups;

    if (pm->spinup_delay_count > 0) {
        float sum = 0;
        for (int i = 0; i < pm->spinup_delay_count; i++) {
            sum += pm->spinup_delays[i];
        }
        stats.avg_spinup_delay_ms = sum / pm->spinup_delay_count;
    }

    /* Power consumption based on state */
    switch (pm->state) {
        case POWER_STATE_ACTIVE: stats.power_watts = 10.0; break;
        case POWER_STATE_IDLE: stats.power_watts = 5.0; break;
        case POWER_STATE_STANDBY: stats.power_watts = 0.5; break;
        default: stats.power_watts = 0.0; break;
    }

    return stats;
}

void power_set_profile(DiskPowerManager *pm, const char *profile) {
    if (strcmp(profile, "performance") == 0) {
        pm->idle_timeout_ms = 60000;
        pm->standby_timeout_ms = 300000;
    } else if (strcmp(profile, "balanced") == 0) {
        pm->idle_timeout_ms = 10000;
        pm->standby_timeout_ms = 60000;
    } else if (strcmp(profile, "power_saver") == 0) {
        pm->idle_timeout_ms = 5000;
        pm->standby_timeout_ms = 15000;
    }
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

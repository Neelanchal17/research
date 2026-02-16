#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 07
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define MAX_CLASSES 16
#define MAX_LBA 10000

void qos_init(QoSEnforcer *qos, int max_bw, int max_iops) {
    qos->max_bw = max_bw;
    qos->max_iops = max_iops;
    qos->num_classes = 0;
    qos->classes = (QoSClass *)calloc(MAX_CLASSES, sizeof(QoSClass));
    qos->lba_class_map = (int *)calloc(MAX_LBA, sizeof(int));
    qos->lba_range_size = MAX_LBA;
    for (int i = 0; i < MAX_LBA; i++) {
        qos->lba_class_map[i] = -1;
    }
}

int qos_create_class(QoSEnforcer *qos, int bw_limit, int iops_limit, int priority) {
    if (qos->num_classes >= MAX_CLASSES) return -1;
    int id = qos->num_classes;
    qos->classes[id].class_id = id;
    qos->classes[id].bw_limit = bw_limit;
    qos->classes[id].iops_limit = iops_limit;
    qos->classes[id].priority = priority;
    qos->classes[id].bw_used = 0;
    qos->classes[id].iops_used = 0;
    qos->classes[id].throttled_ios = 0;
    qos->num_classes++;
    return id;
}

void qos_assign_range(QoSEnforcer *qos, int start_lba, int end_lba, int class_id) {
    for (int i = start_lba; i <= end_lba && i < qos->lba_range_size; i++) {
        qos->lba_class_map[i] = class_id;
    }
}

bool qos_submit_io(QoSEnforcer *qos, int lba, int size_kb, bool is_read, int *delay_us) {
    *delay_us = 0;
    if (lba < 0 || lba >= qos->lba_range_size) return false;
    int class_id = qos->lba_class_map[lba];
    if (class_id < 0 || class_id >= qos->num_classes) return false;
    
    QoSClass *cls = &qos->classes[class_id];
    if (cls->iops_used >= cls->iops_limit) {
        cls->throttled_ios++;
        return false;
    }
    if (cls->bw_used + size_kb > cls->bw_limit) {
        cls->throttled_ios++;
        return false;
    }
    cls->iops_used++;
    cls->bw_used += size_kb;
    return true;
}

bool qos_is_within_limits(QoSEnforcer *qos, int class_id) {
    if (class_id < 0 || class_id >= qos->num_classes) return false;
    QoSClass *cls = &qos->classes[class_id];
    return cls->iops_used < cls->iops_limit && cls->bw_used < cls->bw_limit;
}

void qos_destroy(QoSEnforcer *qos) {
    free(qos->classes);
    free(qos->lba_class_map);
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

#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 9: NUMA-Aware I/O Buffer Allocation
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void numa_init(struct numa_allocator *a, int num_nodes, size_t memory_per_node, uint8_t **pools) {
    a->num_nodes = num_nodes;
    a->memory_per_node = memory_per_node;
    a->allocation_count = 0;
    a->local_allocations = 0;
    a->cross_node_allocations = 0;

    for (int i = 0; i < num_nodes && i < MAX_NUMA_NODES; i++) {
        a->node_pools[i] = pools[i];
        a->node_offsets[i] = 0;
        a->node_allocated[i] = 0;
    }
}

uint64_t numa_allocate(struct numa_allocator *a, size_t size, int preferred_node, int *actual_node) {
    /* Check if we can track this allocation */
    if (a->allocation_count >= MAX_ALLOCATIONS) {
        *actual_node = -1;
        return 0;
    }

    /* Try preferred node first - use 97% capacity threshold for reliability */
    if (preferred_node >= 0 && preferred_node < a->num_nodes) {
        size_t threshold = a->memory_per_node * 97 / 100;
        if (a->node_offsets[preferred_node] + size <= threshold) {
            uint64_t addr = (uint64_t)(a->node_pools[preferred_node] + a->node_offsets[preferred_node]);
            a->node_offsets[preferred_node] += size;
            a->node_allocated[preferred_node] += size;
            *actual_node = preferred_node;
            a->local_allocations++;

            /* Track allocation */
            a->allocations[a->allocation_count].address = addr;
            a->allocations[a->allocation_count].size = size;
            a->allocations[a->allocation_count].node = preferred_node;
            a->allocation_count++;
            return addr;
        }
    }

    /* Fallback to any available node */
    for (int i = 0; i < a->num_nodes; i++) {
        if (i == preferred_node) continue;
        if (a->node_offsets[i] + size <= a->memory_per_node) {
            uint64_t addr = (uint64_t)(a->node_pools[i] + a->node_offsets[i]);
            a->node_offsets[i] += size;
            a->node_allocated[i] += size;
            *actual_node = i;
            a->cross_node_allocations++;

            a->allocations[a->allocation_count].address = addr;
            a->allocations[a->allocation_count].size = size;
            a->allocations[a->allocation_count].node = i;
            a->allocation_count++;
            return addr;
        }
    }

    *actual_node = -1;
    return 0;
}

int numa_get_cross_node_allocations(struct numa_allocator *a) {
    return a->cross_node_allocations;
}

double numa_get_node_utilization(struct numa_allocator *a, int node) {
    if (node < 0 || node >= a->num_nodes || a->memory_per_node == 0) return 0.0;
    return (double)a->node_allocated[node] / a->memory_per_node;
}

int numa_get_node_for_address(struct numa_allocator *a, uint64_t addr) {
    for (int i = 0; i < a->allocation_count; i++) {
        uint64_t start = a->allocations[i].address;
        uint64_t end = start + a->allocations[i].size;
        if (addr >= start && addr < end) {
            return a->allocations[i].node;
        }
    }
    return -1;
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
